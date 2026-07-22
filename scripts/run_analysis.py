from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "analysis" / "outputs"
IMAGE_DIR = PROJECT_ROOT / "docs" / "images"


def load_sources() -> dict[str, pd.DataFrame]:
    required = [
        "source_operational_daily",
        "source_finance_daily",
        "source_reported_kpis",
        "source_refresh_log",
        "source_stakeholder_requests",
        "source_budget_forecast",
    ]
    sources = {}
    for name in required:
        path = DATA_DIR / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing required source file: {path}")
        sources[name] = pd.read_csv(path)
    return sources


def write_sqlite(sources: dict[str, pd.DataFrame]) -> Path:
    db_path = OUTPUT_DIR / "hospital_reporting_assurance.sqlite"
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as conn:
        for table_name, frame in sources.items():
            frame.to_sql(table_name, conn, index=False, if_exists="replace")
    return db_path


def build_actuals(ops: pd.DataFrame, fin: pd.DataFrame) -> pd.DataFrame:
    ops = ops.copy()
    fin = fin.copy()
    ops["month"] = pd.to_datetime(ops["service_date"]).dt.to_period("M").astype(str)
    merged = ops.merge(fin, on=["service_date", "department_id", "department_name"], how="left")
    actuals = merged.groupby(["month", "department_id", "department_name"], as_index=False).agg(
        encounters=("encounters", "sum"),
        target_encounters=("target_encounters", "sum"),
        productive_hours=("productive_hours", "sum"),
        budgeted_hours=("budgeted_hours", "sum"),
        net_revenue=("net_revenue", "sum"),
        total_expense=("total_expense", "sum"),
        average_wait_minutes=("average_wait_minutes", "mean"),
        avg_length_of_stay_hours=("avg_length_of_stay_hours", "mean"),
    )
    actuals["operating_margin_pct"] = (actuals["net_revenue"] - actuals["total_expense"]) / actuals["net_revenue"].replace(0, np.nan)
    actuals["productive_hours_per_encounter"] = actuals["productive_hours"] / actuals["encounters"].replace(0, np.nan)
    actuals["volume_variance_pct"] = (actuals["encounters"] - actuals["target_encounters"]) / actuals["target_encounters"].replace(0, np.nan)
    actuals["expense_variance_pct"] = (actuals["total_expense"] - actuals["budgeted_hours"] * 72) / (actuals["budgeted_hours"] * 72).replace(0, np.nan)
    return actuals


def build_reconciliation(actuals: pd.DataFrame, reported: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    long_actuals = actuals.melt(
        id_vars=["month", "department_id", "department_name"],
        value_vars=[
            "encounters",
            "net_revenue",
            "total_expense",
            "operating_margin_pct",
            "productive_hours_per_encounter",
            "average_wait_minutes",
            "avg_length_of_stay_hours",
        ],
        var_name="metric_name",
        value_name="actual_value",
    ).dropna()
    reported = reported.rename(columns={"report_month": "month"})
    recon = long_actuals.merge(
        reported[["month", "department_id", "metric_name", "reported_value", "refresh_status", "definition_version"]],
        on=["month", "department_id", "metric_name"],
        how="left",
    )
    recon["absolute_difference"] = (recon["reported_value"] - recon["actual_value"]).abs()
    recon["relative_difference_pct"] = recon["absolute_difference"] / recon["actual_value"].abs().replace(0, np.nan)
    recon["exception_flag"] = recon["relative_difference_pct"] > np.where(recon["metric_name"].str.contains("pct"), 0.025, 0.035)
    recon["late_or_partial_refresh"] = recon["refresh_status"].isin(["late", "partial"])
    summary = recon.groupby("metric_name", as_index=False).agg(
        records_checked=("metric_name", "size"),
        exception_count=("exception_flag", "sum"),
        avg_relative_difference_pct=("relative_difference_pct", "mean"),
        max_relative_difference_pct=("relative_difference_pct", "max"),
        late_or_partial_refreshes=("late_or_partial_refresh", "sum"),
    )
    summary["exception_rate_pct"] = summary["exception_count"] / summary["records_checked"]
    summary = summary.sort_values(["exception_rate_pct", "max_relative_difference_pct"], ascending=False)
    return recon, summary


def build_forecast_variance(actuals: pd.DataFrame, forecast: pd.DataFrame) -> pd.DataFrame:
    long_actuals = actuals.melt(
        id_vars=["month", "department_id", "department_name"],
        value_vars=["encounters", "net_revenue", "total_expense", "productive_hours"],
        var_name="metric_name",
        value_name="actual_value",
    )
    forecast = forecast.rename(columns={"forecast_month": "month"})
    merged = long_actuals.merge(
        forecast[["month", "department_id", "metric_name", "budget_value", "forecast_value"]],
        on=["month", "department_id", "metric_name"],
        how="left",
    )
    merged["forecast_variance_pct"] = (merged["actual_value"] - merged["forecast_value"]) / merged["forecast_value"].replace(0, np.nan)
    merged["budget_variance_pct"] = (merged["actual_value"] - merged["budget_value"]) / merged["budget_value"].replace(0, np.nan)
    merged["variance_band"] = pd.cut(
        merged["forecast_variance_pct"].abs(),
        bins=[-0.01, 0.03, 0.06, 1],
        labels=["green", "watch", "action"],
    )
    return merged.sort_values("forecast_variance_pct", key=lambda series: series.abs(), ascending=False)


def build_quality_exceptions(recon: pd.DataFrame, refresh_log: pd.DataFrame) -> pd.DataFrame:
    recon_ex = recon.loc[recon["exception_flag"]].copy()
    recon_ex["exception_type"] = "source_to_report_variance"
    recon_ex["source_system"] = "BI_REPORTING"
    recon_ex["estimated_exposure"] = np.where(
        recon_ex["metric_name"].isin(["net_revenue", "total_expense"]),
        recon_ex["absolute_difference"],
        recon_ex["absolute_difference"] * 1000,
    )
    refresh_ex = refresh_log.loc[
        (refresh_log["load_status"].isin(["warning", "failed"]))
        | (refresh_log["extract_minutes"] > refresh_log["refresh_sla_minutes"])
        | (refresh_log["validation_errors"] >= 6)
    ].copy()
    refresh_ex["month"] = pd.to_datetime(refresh_ex["extract_date"]).dt.to_period("M").astype(str)
    refresh_ex["department_id"] = "ALL"
    refresh_ex["department_name"] = "All reporting consumers"
    refresh_ex["metric_name"] = "source_refresh_reliability"
    refresh_ex["absolute_difference"] = refresh_ex["validation_errors"]
    refresh_ex["relative_difference_pct"] = refresh_ex["validation_errors"] / refresh_ex["rows_extracted"].replace(0, np.nan)
    refresh_ex["exception_type"] = "refresh_or_validation_exception"
    refresh_ex["estimated_exposure"] = refresh_ex["validation_errors"] * 175
    refresh_out = refresh_ex[
        [
            "month",
            "department_id",
            "department_name",
            "metric_name",
            "source_system",
            "exception_type",
            "absolute_difference",
            "relative_difference_pct",
            "estimated_exposure",
        ]
    ]
    recon_out = recon_ex[
        [
            "month",
            "department_id",
            "department_name",
            "metric_name",
            "source_system",
            "exception_type",
            "absolute_difference",
            "relative_difference_pct",
            "estimated_exposure",
        ]
    ]
    return pd.concat([recon_out, refresh_out], ignore_index=True).sort_values("estimated_exposure", ascending=False)


def build_decision_table(actuals: pd.DataFrame, dq: pd.DataFrame, requests: pd.DataFrame) -> pd.DataFrame:
    exposure = dq.groupby("department_id", as_index=False).agg(
        exception_count=("exception_type", "size"),
        estimated_exposure=("estimated_exposure", "sum"),
    )
    actual_latest = actuals.loc[actuals["month"] == actuals["month"].max()].copy()
    table = actual_latest.merge(exposure, on="department_id", how="left").fillna({"exception_count": 0, "estimated_exposure": 0})
    request_pressure = requests.groupby("domain", as_index=False).size()
    automation_candidates = int(requests["automation_candidate"].sum())
    table["priority_score"] = (
        table["exception_count"] * 1.8
        + table["estimated_exposure"] / 100000
        + table["volume_variance_pct"].abs() * 10
        + table["expense_variance_pct"].clip(lower=0) * 4
    )
    table["recommended_action"] = np.select(
        [
            table["department_id"].eq("ED"),
            table["department_id"].isin(["SURG", "ICU"]),
            table["estimated_exposure"] > table["estimated_exposure"].quantile(0.75),
        ],
        [
            "Stabilize ED wait-time and encounter definitions before the next executive scorecard.",
            "Reconcile finance and productivity definitions with department leaders before month close.",
            "Add automated exception routing for high-exposure dashboard variances.",
        ],
        default="Monitor through standard monthly variance review.",
    )
    table["post_action_measure"] = "exception rate, forecast variance, stakeholder turnaround"
    top_domains = ", ".join(request_pressure.sort_values("size", ascending=False).head(3)["domain"].tolist())
    table["request_context"] = f"{automation_candidates} automation candidates; top request domains: {top_domains}"
    return table.sort_values("priority_score", ascending=False)


def save_images(recon_summary: pd.DataFrame, actuals: pd.DataFrame, decision: pd.DataFrame) -> None:
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    fig, ax = plt.subplots(figsize=(10, 5.8))
    plot_data = recon_summary.sort_values("exception_rate_pct", ascending=True)
    colors = ["#2f6f73" if value < 0.2 else "#b5533c" for value in plot_data["exception_rate_pct"]]
    ax.barh(plot_data["metric_name"], plot_data["exception_rate_pct"] * 100, color=colors)
    ax.set_title("Source-to-report exception rate by executive KPI")
    ax.set_xlabel("Exception rate (%)")
    ax.set_ylabel("")
    ax.axvline(15, color="#7a5195", linestyle="--", linewidth=1.2, label="15% watch threshold")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(IMAGE_DIR / "source_to_report_exception_rates.png", dpi=170)
    plt.close(fig)

    heat = actuals.pivot_table(
        index="department_name",
        columns="month",
        values="volume_variance_pct",
        aggfunc="mean",
    ).sort_index()
    fig, ax = plt.subplots(figsize=(9, 6.4))
    image = ax.imshow(heat.values * 100, cmap="RdYlGn", aspect="auto", vmin=-12, vmax=12)
    ax.set_xticks(range(len(heat.columns)), heat.columns)
    ax.set_yticks(range(len(heat.index)), heat.index)
    ax.set_title("Operational volume variance by department and month")
    for y in range(len(heat.index)):
        for x in range(len(heat.columns)):
            ax.text(x, y, f"{heat.values[y, x] * 100:.1f}%", ha="center", va="center", fontsize=7)
    fig.colorbar(image, ax=ax, label="Actual vs target volume variance (%)")
    fig.tight_layout()
    fig.savefig(IMAGE_DIR / "operational_volume_variance_heatmap.png", dpi=170)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9.5, 5.8))
    top = decision.head(9).copy()
    sizes = 120 + top["exception_count"] * 18
    ax.scatter(top["priority_score"], top["estimated_exposure"] / 1000, s=sizes, color="#4f6d7a", alpha=0.78, edgecolor="#17324d")
    for row in top.itertuples(index=False):
        ax.annotate(row.department_id, (row.priority_score, row.estimated_exposure / 1000), xytext=(5, 4), textcoords="offset points", fontsize=9)
    ax.set_title("Executive decision queue: exposure versus priority score")
    ax.set_xlabel("Priority score")
    ax.set_ylabel("Estimated reporting exposure ($000s)")
    fig.tight_layout()
    fig.savefig(IMAGE_DIR / "executive_decision_queue.png", dpi=170)
    plt.close(fig)


def write_findings(summary: dict[str, object], decision: pd.DataFrame, recon_summary: pd.DataFrame, forecast_variance: pd.DataFrame) -> None:
    top = decision.iloc[0]
    top_forecast = forecast_variance.iloc[0]
    md = f"""# Executive Findings

This brief uses honest synthetic, aggregated hospital operations data to show how a Business Analyst I could validate a recurring source-to-report executive scorecard before leadership acts on it.

## What The Analysis Says

- {int(summary["source_rows"]):,} synthetic source rows were reconciled across operations, finance, BI reporting, refresh logs, stakeholder requests, and budget forecasts.
- {summary["reconciliation_records_checked"]:,} source-to-report KPI records were checked, with an overall exception rate of {summary["overall_exception_rate_pct"]:.1%}.
- The highest-priority department in the decision queue is {top.department_name}, with {int(top.exception_count)} exceptions and ${top.estimated_exposure:,.0f} in estimated reporting exposure.
- The largest forecast variance is {top_forecast.department_name} / {top_forecast.metric_name}, at {top_forecast.forecast_variance_pct:.1%} versus forecast.
- {summary["automation_candidate_requests"]} stakeholder requests were tagged as automation candidates, mostly around repeatable scorecard, SQL extract, and variance brief work.

## Recommendations

1. Resolve ED wait-time and encounter-count definition drift before the next executive scorecard because those metrics affect operational escalation and staffing interpretation.
2. Add automated source-to-report exception routing for finance-facing metrics above the 3.5% variance threshold, starting with net revenue and total expense.
3. Move recurring stakeholder requests into a governed extract queue with named metric definitions, owner review, and pass/fail checks before dashboard refresh.
4. Review forecast variance bands monthly with Finance, Operations, and IT/Data so budget variance, productivity, and utilization issues are separated from data defects.

## Caveats

The data is synthetic and aggregated. It does not contain PHI, claims, patient-level records, clinical outcomes, or Centinela internal data. The project demonstrates source-to-report methods, not an assessment of Centinela performance.
"""
    (PROJECT_ROOT / "analysis" / "executive_findings.md").write_text(md)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    sources = load_sources()
    db_path = write_sqlite(sources)
    actuals = build_actuals(sources["source_operational_daily"], sources["source_finance_daily"])
    recon, recon_summary = build_reconciliation(actuals, sources["source_reported_kpis"])
    forecast_variance = build_forecast_variance(actuals, sources["source_budget_forecast"])
    dq = build_quality_exceptions(recon, sources["source_refresh_log"])
    decision = build_decision_table(actuals, dq, sources["source_stakeholder_requests"])

    actuals.to_csv(OUTPUT_DIR / "monthly_actuals.csv", index=False)
    recon.to_csv(OUTPUT_DIR / "source_to_report_reconciliation_detail.csv", index=False)
    recon_summary.to_csv(OUTPUT_DIR / "source_to_report_reconciliation_summary.csv", index=False)
    forecast_variance.to_csv(OUTPUT_DIR / "forecast_variance.csv", index=False)
    dq.to_csv(OUTPUT_DIR / "data_quality_exceptions.csv", index=False)
    decision.to_csv(OUTPUT_DIR / "executive_decision_queue.csv", index=False)
    automation_extract = sources["source_stakeholder_requests"].loc[lambda df: df["automation_candidate"].astype(bool)].copy()
    automation_extract.to_csv(OUTPUT_DIR / "automation_ready_request_extract.csv", index=False)

    summary = {
        "source_rows": int(sum(len(frame) for frame in sources.values())),
        "sqlite_database": str(db_path.relative_to(PROJECT_ROOT)),
        "reconciliation_records_checked": int(len(recon)),
        "overall_exception_rate_pct": float(recon["exception_flag"].mean()),
        "refresh_exceptions": int(((sources["source_refresh_log"]["load_status"].isin(["warning", "failed"])) | (sources["source_refresh_log"]["validation_errors"] >= 6)).sum()),
        "automation_candidate_requests": int(sources["source_stakeholder_requests"]["automation_candidate"].astype(bool).sum()),
        "top_decision_department": str(decision.iloc[0]["department_name"]),
        "top_decision_estimated_exposure": float(decision.iloc[0]["estimated_exposure"]),
        "evidence_images": [
            "docs/images/source_to_report_exception_rates.png",
            "docs/images/operational_volume_variance_heatmap.png",
            "docs/images/executive_decision_queue.png",
        ],
    }
    (OUTPUT_DIR / "assurance_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    save_images(recon_summary, actuals, decision)
    write_findings(summary, decision, recon_summary, forecast_variance)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
