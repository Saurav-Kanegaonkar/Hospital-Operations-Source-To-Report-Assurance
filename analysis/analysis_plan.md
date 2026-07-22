# Analysis Plan

## Decision Supported

The project supports a hospital leadership and operations workflow: decide which source-to-report issues should be corrected before recurring executive scorecards are used for staffing, utilization, forecast, productivity, and financial review.

## Source Inputs

- `source_operational_daily.csv`: daily department-level volumes, labor, wait-time, and length-of-stay proxies.
- `source_finance_daily.csv`: daily department-level revenue and expense aggregates.
- `source_reported_kpis.csv`: monthly BI scorecard values to reconcile against source recalculations.
- `source_refresh_log.csv`: extract, load, SLA, and validation status by source system.
- `source_stakeholder_requests.csv`: analytics intake queue and automation candidate tags.
- `source_budget_forecast.csv`: planning-cycle budget and forecast values by metric.

## Method

1. Generate deterministic synthetic source files with `scripts/generate_synthetic_sources.py`.
2. Load all source files into a local SQLite database for inspectable SQL validation.
3. Recalculate monthly KPI values from operational and finance source data.
4. Compare recalculated values with the published BI report layer.
5. Flag source-to-report variances, stale definitions, late refreshes, validation errors, and forecast bands.
6. Rank departments by exception count, estimated reporting exposure, volume variance, and expense variance.
7. Produce CSV outputs, rendered evidence images, and an executive findings brief.

## EDA Coverage

- Row-count coverage by source table and reporting grain.
- Distribution checks for volume, productive hours, revenue, expense, and refresh time.
- Outlier checks through exception thresholds and variance bands.
- Segment checks by department, service line, month, source system, and stakeholder group.
- Data quality checks for duplicate source rows, missing finance-operational joins, stale definitions, and late/partial refreshes.

## Thresholds

- Source-to-report exception threshold: 3.5% relative difference for most measures.
- Percentage metric exception threshold: 2.5 percentage points.
- Forecast variance bands: green below 3%, watch from 3% to 6%, action above 6%.
- Refresh SLA: source extracts should complete within 35 minutes with fewer than 6 validation errors.

## Non-Claims

This is a synthetic analysis artifact. It does not evaluate Centinela Hospital Medical Center performance and does not use PHI, claims, patient-level records, internal hospital systems, or clinical outcomes.
