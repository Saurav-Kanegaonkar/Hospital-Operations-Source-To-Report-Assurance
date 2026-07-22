-- Hospital Operations Source-to-Report Assurance
-- SQL validation checks designed for SQLite after the CSVs are loaded by scripts/run_analysis.py.

-- 1. Confirm daily operations rows reconcile to one row per department per service date.
SELECT service_date, department_id, COUNT(*) AS row_count
FROM source_operational_daily
GROUP BY service_date, department_id
HAVING COUNT(*) <> 1;

-- 2. Identify finance rows without a matching operational row.
SELECT f.service_date, f.department_id, f.net_revenue, f.total_expense
FROM source_finance_daily f
LEFT JOIN source_operational_daily o
  ON f.service_date = o.service_date
 AND f.department_id = o.department_id
WHERE o.department_id IS NULL;

-- 3. Find refresh loads that missed the reporting SLA or failed validation.
SELECT extract_date, source_system, load_status, extract_minutes, refresh_sla_minutes, validation_errors
FROM source_refresh_log
WHERE load_status IN ('warning', 'failed')
   OR extract_minutes > refresh_sla_minutes
   OR validation_errors >= 6
ORDER BY extract_date, source_system;

-- 4. Recalculate monthly operating margin from source finance and operations.
WITH monthly AS (
  SELECT
    substr(f.service_date, 1, 7) AS report_month,
    f.department_id,
    SUM(f.net_revenue) AS net_revenue,
    SUM(f.total_expense) AS total_expense
  FROM source_finance_daily f
  GROUP BY 1, 2
)
SELECT
  report_month,
  department_id,
  ROUND((net_revenue - total_expense) / NULLIF(net_revenue, 0), 4) AS recalculated_operating_margin_pct
FROM monthly;

-- 5. Flag dashboard KPI records that use an older metric definition.
SELECT report_month, department_id, metric_name, definition_version
FROM source_reported_kpis
WHERE definition_version <> 'v2026.1';

-- 6. Identify automation-ready stakeholder requests for a repeatable workflow queue.
SELECT stakeholder_group, domain, requested_output, COUNT(*) AS request_count
FROM source_stakeholder_requests
WHERE automation_candidate = 'True'
GROUP BY stakeholder_group, domain, requested_output
ORDER BY request_count DESC;
