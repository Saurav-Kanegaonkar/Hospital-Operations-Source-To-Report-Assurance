from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RNG = np.random.default_rng(20260722)


DEPARTMENTS = [
    ("ED", "Emergency Department", "Emergency"),
    ("MS", "Medical Surgical", "Inpatient"),
    ("ICU", "Intensive Care", "Inpatient"),
    ("TEL", "Telemetry", "Inpatient"),
    ("SURG", "Surgery", "Procedural"),
    ("IMG", "Imaging", "Diagnostic"),
    ("LAB", "Laboratory", "Diagnostic"),
    ("PHARM", "Pharmacy", "Ancillary"),
    ("RESP", "Respiratory Therapy", "Ancillary"),
    ("CASE", "Case Management", "Care Coordination"),
    ("ACCESS", "Patient Access", "Revenue Cycle"),
    ("EVS", "Environmental Services", "Support"),
]

SYSTEMS = [
    ("EHR_ADT", "ADT census and encounter extracts"),
    ("ERP_GL", "general ledger and expense feed"),
    ("TIMEKEEPING", "productive and overtime hours"),
    ("SCHEDULING", "procedural and imaging schedules"),
    ("BI_REPORTING", "published reporting layer"),
]

METRICS = [
    "encounters",
    "net_revenue",
    "total_expense",
    "operating_margin_pct",
    "productive_hours_per_encounter",
    "average_wait_minutes",
    "avg_length_of_stay_hours",
]


def write_csv(df: pd.DataFrame, name: str) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATA_DIR / name, index=False)


def build_operational_daily(dates: pd.DatetimeIndex) -> pd.DataFrame:
    rows = []
    base_volume = {
        "ED": 155,
        "MS": 92,
        "ICU": 23,
        "TEL": 58,
        "SURG": 42,
        "IMG": 115,
        "LAB": 430,
        "PHARM": 265,
        "RESP": 75,
        "CASE": 68,
        "ACCESS": 180,
        "EVS": 118,
    }
    base_hours_per_encounter = {
        "ED": 1.15,
        "MS": 4.7,
        "ICU": 11.2,
        "TEL": 5.4,
        "SURG": 2.6,
        "IMG": 0.7,
        "LAB": 0.14,
        "PHARM": 0.22,
        "RESP": 0.95,
        "CASE": 1.3,
        "ACCESS": 0.35,
        "EVS": 0.42,
    }

    for day_number, service_date in enumerate(dates):
        dow_factor = 0.88 if service_date.dayofweek >= 5 else 1.0
        winter_factor = 1.08 if service_date.month in [1, 2] else 1.0
        month_pressure = 1.04 if service_date.month == 3 else 0.98 if service_date.month == 4 else 1.0
        for department_id, department_name, service_line in DEPARTMENTS:
            volume_noise = RNG.normal(1.0, 0.08)
            encounters = max(2, int(base_volume[department_id] * dow_factor * winter_factor * month_pressure * volume_noise))
            target_encounters = int(base_volume[department_id] * dow_factor * winter_factor)
            hours_per_encounter = base_hours_per_encounter[department_id] * RNG.normal(1.0, 0.07)
            productive_hours = round(encounters * hours_per_encounter, 2)
            budgeted_hours = round(target_encounters * base_hours_per_encounter[department_id] * 1.01, 2)
            overtime_pressure = max(0, productive_hours - budgeted_hours)
            overtime_hours = round(overtime_pressure * RNG.uniform(0.18, 0.35), 2)
            average_wait = np.nan
            avg_los = np.nan
            if department_id == "ED":
                average_wait = round(34 + (encounters - target_encounters) * 0.11 + RNG.normal(0, 4.5), 1)
            if service_line == "Inpatient":
                avg_los = round({"MS": 4.1, "ICU": 5.8, "TEL": 3.6}[department_id] * RNG.normal(1.0, 0.08), 2)
            staffed_beds = {"MS": 108, "ICU": 28, "TEL": 74}.get(department_id, 0)
            occupied_bed_days = round(min(staffed_beds, encounters * RNG.uniform(0.58, 0.82)), 1) if staffed_beds else 0
            cancelled_cases = int(max(0, RNG.poisson(1.3 if department_id == "SURG" else 0.15)))
            transfers_out = int(max(0, RNG.poisson(2.4 if department_id == "ED" else 0.3)))
            rows.append(
                {
                    "service_date": service_date.date().isoformat(),
                    "department_id": department_id,
                    "department_name": department_name,
                    "service_line": service_line,
                    "encounters": encounters,
                    "target_encounters": target_encounters,
                    "productive_hours": productive_hours,
                    "budgeted_hours": budgeted_hours,
                    "overtime_hours": overtime_hours,
                    "average_wait_minutes": average_wait,
                    "avg_length_of_stay_hours": avg_los,
                    "staffed_beds": staffed_beds,
                    "occupied_bed_days": occupied_bed_days,
                    "transfers_out": transfers_out,
                    "cancelled_cases": cancelled_cases,
                    "source_batch_id": f"OPS-{service_date:%Y%m%d}-{day_number % 3}",
                }
            )
    return pd.DataFrame(rows)


def build_finance_daily(operational: pd.DataFrame) -> pd.DataFrame:
    rows = []
    revenue_rate = {
        "ED": 640,
        "MS": 1750,
        "ICU": 5200,
        "TEL": 2450,
        "SURG": 7800,
        "IMG": 720,
        "LAB": 95,
        "PHARM": 155,
        "RESP": 390,
        "CASE": 120,
        "ACCESS": 70,
        "EVS": 0,
    }
    labor_rate = {
        "ED": 82,
        "MS": 68,
        "ICU": 95,
        "TEL": 70,
        "SURG": 88,
        "IMG": 62,
        "LAB": 47,
        "PHARM": 58,
        "RESP": 63,
        "CASE": 55,
        "ACCESS": 39,
        "EVS": 31,
    }
    for row in operational.itertuples(index=False):
        payer_factor = RNG.normal(0.83, 0.035)
        gross_revenue = row.encounters * revenue_rate[row.department_id] * RNG.normal(1.0, 0.05)
        net_revenue = gross_revenue * payer_factor
        labor_expense = (row.productive_hours + row.overtime_hours * 1.5) * labor_rate[row.department_id] * RNG.normal(1.0, 0.04)
        supply_expense = row.encounters * revenue_rate[row.department_id] * RNG.uniform(0.035, 0.145)
        purchased_services_expense = row.encounters * RNG.uniform(8, 42)
        total_expense = labor_expense + supply_expense + purchased_services_expense
        rows.append(
            {
                "service_date": row.service_date,
                "department_id": row.department_id,
                "department_name": row.department_name,
                "gross_revenue": round(gross_revenue, 2),
                "contractual_allowance": round(gross_revenue - net_revenue, 2),
                "net_revenue": round(net_revenue, 2),
                "labor_expense": round(labor_expense, 2),
                "supply_expense": round(supply_expense, 2),
                "purchased_services_expense": round(purchased_services_expense, 2),
                "total_expense": round(total_expense, 2),
                "source_batch_id": f"FIN-{pd.to_datetime(row.service_date):%Y%m%d}-{row.department_id}",
            }
        )
    return pd.DataFrame(rows)


def monthly_actuals(operational: pd.DataFrame, finance: pd.DataFrame) -> pd.DataFrame:
    ops = operational.copy()
    fin = finance.copy()
    ops["month"] = pd.to_datetime(ops["service_date"]).dt.to_period("M").astype(str)
    merged = ops.merge(fin, on=["service_date", "department_id", "department_name"], how="left")
    grouped = merged.groupby(["month", "department_id", "department_name"], as_index=False).agg(
        encounters=("encounters", "sum"),
        target_encounters=("target_encounters", "sum"),
        productive_hours=("productive_hours", "sum"),
        budgeted_hours=("budgeted_hours", "sum"),
        net_revenue=("net_revenue", "sum"),
        total_expense=("total_expense", "sum"),
        average_wait_minutes=("average_wait_minutes", "mean"),
        avg_length_of_stay_hours=("avg_length_of_stay_hours", "mean"),
    )
    grouped["operating_margin_pct"] = (grouped["net_revenue"] - grouped["total_expense"]) / grouped["net_revenue"].replace(0, np.nan)
    grouped["productive_hours_per_encounter"] = grouped["productive_hours"] / grouped["encounters"]
    return grouped


def build_reported_kpis(actuals: pd.DataFrame) -> pd.DataFrame:
    rows = []
    metric_noise = {
        "encounters": 0.006,
        "net_revenue": 0.012,
        "total_expense": 0.014,
        "operating_margin_pct": 0.025,
        "productive_hours_per_encounter": 0.018,
        "average_wait_minutes": 0.03,
        "avg_length_of_stay_hours": 0.025,
    }
    high_risk_departments = {"ED", "SURG", "ICU", "ACCESS"}
    for row in actuals.itertuples(index=False):
        for metric in METRICS:
            actual = getattr(row, metric)
            if pd.isna(actual):
                continue
            bias = 1.0
            if row.department_id in high_risk_departments and metric in ["net_revenue", "total_expense", "operating_margin_pct"]:
                bias += RNG.choice([-.045, .038, .0], p=[.32, .22, .46])
            if row.department_id == "ED" and metric in ["average_wait_minutes", "encounters"]:
                bias += RNG.choice([.055, -.025, .0], p=[.35, .2, .45])
            reported = float(actual) * bias * RNG.normal(1.0, metric_noise[metric])
            rows.append(
                {
                    "report_month": row.month,
                    "department_id": row.department_id,
                    "department_name": row.department_name,
                    "metric_name": metric,
                    "reported_value": round(reported, 4),
                    "source_report": "monthly_executive_scorecard",
                    "refresh_status": RNG.choice(["on_time", "on_time", "late", "partial"], p=[0.72, 0.14, 0.09, 0.05]),
                    "report_generated_at": f"{row.month}-05T07:{int(RNG.integers(10, 59)):02d}:00",
                    "definition_version": RNG.choice(["v2026.1", "v2026.1", "v2025.4"], p=[0.78, 0.12, 0.10]),
                }
            )
    return pd.DataFrame(rows)


def build_refresh_log(dates: pd.DatetimeIndex) -> pd.DataFrame:
    rows = []
    for extract_date in dates:
        for source_system, source_description in SYSTEMS:
            expected_rows = int(RNG.integers(900, 1800))
            status = RNG.choice(["success", "success", "success", "warning", "failed"], p=[0.74, 0.12, 0.08, 0.05, 0.01])
            loaded = expected_rows if status == "success" else int(expected_rows * RNG.uniform(0.72, 0.98))
            extract_minutes = round(float(RNG.normal(24, 7)), 1)
            validation_errors = int(RNG.poisson(0.8 if status == "success" else 8))
            if source_system == "BI_REPORTING" and extract_date.dayofweek == 0:
                extract_minutes += float(RNG.uniform(12, 32))
                validation_errors += int(RNG.integers(2, 11))
            rows.append(
                {
                    "extract_date": extract_date.date().isoformat(),
                    "source_system": source_system,
                    "source_description": source_description,
                    "load_status": status,
                    "rows_extracted": expected_rows,
                    "rows_loaded": loaded,
                    "extract_minutes": extract_minutes,
                    "refresh_sla_minutes": 35,
                    "validation_errors": validation_errors,
                    "automation_ready_flag": status != "failed" and validation_errors < 6,
                }
            )
    return pd.DataFrame(rows)


def build_stakeholder_requests(dates: pd.DatetimeIndex) -> pd.DataFrame:
    stakeholder_groups = ["Executive Team", "Finance", "Operations", "Nursing Leadership", "Revenue Cycle", "Quality", "IT/Data"]
    domains = ["forecast variance", "productivity", "source reconciliation", "report defect", "utilization", "automation extract"]
    rows = []
    for idx in range(220):
        opened = dates[int(RNG.integers(0, len(dates)))]
        priority = RNG.choice(["P1", "P2", "P3"], p=[0.12, 0.43, 0.45])
        days_to_close = int(max(1, RNG.normal(3 if priority == "P1" else 6 if priority == "P2" else 10, 2.1)))
        status = RNG.choice(["closed", "closed", "closed", "in_review", "open"], p=[0.60, 0.16, 0.08, 0.10, 0.06])
        rows.append(
            {
                "request_id": f"REQ-{idx + 1:04d}",
                "opened_date": opened.date().isoformat(),
                "stakeholder_group": RNG.choice(stakeholder_groups),
                "domain": RNG.choice(domains),
                "priority": priority,
                "status": status,
                "days_to_close": days_to_close if status == "closed" else "",
                "automation_candidate": bool(RNG.choice([True, False], p=[0.38, 0.62])),
                "requested_output": RNG.choice(["scorecard", "SQL extract", "Excel pivot", "definition change", "variance brief"]),
            }
        )
    return pd.DataFrame(rows)


def build_budget_forecast(actuals: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for row in actuals.itertuples(index=False):
        for metric in ["encounters", "net_revenue", "total_expense", "productive_hours"]:
            actual = float(getattr(row, metric))
            budget = actual * RNG.normal(0.985, 0.035)
            forecast = actual * RNG.normal(0.993, 0.028)
            rows.append(
                {
                    "forecast_month": row.month,
                    "department_id": row.department_id,
                    "department_name": row.department_name,
                    "metric_name": metric,
                    "budget_value": round(budget, 2),
                    "forecast_value": round(forecast, 2),
                    "planning_cycle": "FY2026_Q2_refresh",
                    "definition_version": "v2026.1",
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    dates = pd.date_range("2026-01-01", "2026-04-30", freq="D")
    operational = build_operational_daily(dates)
    finance = build_finance_daily(operational)
    actuals = monthly_actuals(operational, finance)
    write_csv(operational, "source_operational_daily.csv")
    write_csv(finance, "source_finance_daily.csv")
    write_csv(build_reported_kpis(actuals), "source_reported_kpis.csv")
    write_csv(build_refresh_log(dates), "source_refresh_log.csv")
    write_csv(build_stakeholder_requests(dates), "source_stakeholder_requests.csv")
    write_csv(build_budget_forecast(actuals), "source_budget_forecast.csv")
    manifest = pd.DataFrame(
        [
            {"table_name": "source_operational_daily", "rows": len(operational), "grain": "one row per department per service date"},
            {"table_name": "source_finance_daily", "rows": len(finance), "grain": "one row per department per service date"},
            {"table_name": "source_reported_kpis", "rows": len(build_reported_kpis(actuals)), "grain": "one row per department, month, and reported metric"},
            {"table_name": "source_refresh_log", "rows": len(build_refresh_log(dates)), "grain": "one row per source system per extract date"},
            {"table_name": "source_stakeholder_requests", "rows": 220, "grain": "one row per analytics intake request"},
            {"table_name": "source_budget_forecast", "rows": len(build_budget_forecast(actuals)), "grain": "one row per department, month, and planning metric"},
        ]
    )
    write_csv(manifest, "source_manifest.csv")
    print(f"Generated {sum(item['rows'] for item in manifest.to_dict('records'))} synthetic source rows in {DATA_DIR}")


if __name__ == "__main__":
    main()
