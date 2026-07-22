# Data Dictionary

All data is deterministic, synthetic, aggregated, and created for a source-to-report validation demonstration. The project intentionally avoids PHI, patient-level rows, claims, clinical outcomes, and internal hospital data.

## `data/source_operational_daily.csv`

- Grain: one row per department per service date.
- Key fields: `service_date`, `department_id`, `department_name`.
- Measures: `encounters`, `target_encounters`, `productive_hours`, `budgeted_hours`, `overtime_hours`, `average_wait_minutes`, `avg_length_of_stay_hours`, `staffed_beds`, `occupied_bed_days`, `transfers_out`, `cancelled_cases`.
- Use: recalculates operational KPI variance, utilization, productivity, ED wait-time proxy, and inpatient length-of-stay proxy.

## `data/source_finance_daily.csv`

- Grain: one row per department per service date.
- Key fields: `service_date`, `department_id`, `department_name`.
- Measures: `gross_revenue`, `contractual_allowance`, `net_revenue`, `labor_expense`, `supply_expense`, `purchased_services_expense`, `total_expense`.
- Use: recalculates operating margin, expense exposure, and revenue/expense scorecard metrics.

## `data/source_reported_kpis.csv`

- Grain: one row per month, department, and published KPI.
- Key fields: `report_month`, `department_id`, `metric_name`.
- Measures: `reported_value`.
- Governance fields: `source_report`, `refresh_status`, `report_generated_at`, `definition_version`.
- Use: simulates the BI layer that must reconcile to source-system recalculations.

## `data/source_refresh_log.csv`

- Grain: one row per source system per extract date.
- Key fields: `extract_date`, `source_system`.
- Measures: `rows_extracted`, `rows_loaded`, `extract_minutes`, `refresh_sla_minutes`, `validation_errors`.
- Use: tests dashboard refresh reliability, automation readiness, and validation failure pressure.

## `data/source_stakeholder_requests.csv`

- Grain: one row per analytics intake request.
- Key fields: `request_id`, `opened_date`, `stakeholder_group`, `domain`.
- Measures: `days_to_close`.
- Use: identifies repeatable reporting requests that could become automation-ready extracts.

## `data/source_budget_forecast.csv`

- Grain: one row per department, month, and planning metric.
- Key fields: `forecast_month`, `department_id`, `metric_name`.
- Measures: `budget_value`, `forecast_value`.
- Use: compares actual source values with budget and forecast expectations.

## `data/source_manifest.csv`

- Grain: one row per generated source file.
- Use: quick row-count and source-grain reference for reviewers.
