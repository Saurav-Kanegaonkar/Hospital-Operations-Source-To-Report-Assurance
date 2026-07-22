# Project Discovery Brief

## JD Pain Point

Centinela Hospital Medical Center's Business Analyst I role asks for ETL support, SQL validation, Excel/BI reporting, forecasting, data definitions, governance alignment, and clear recommendations across several business domains. The practical pain point is not only building a dashboard; it is proving that a dashboard can be trusted before leaders use it for operational and financial decisions.

## Stakeholder Workflow

- Executive team: needs a concise view of KPI variance, risk, and recommended action.
- Finance: needs revenue, expense, operating margin, and forecast variance checks.
- Operations and nursing leadership: need utilization, productivity, wait-time, and length-of-stay proxies interpreted separately from data defects.
- IT/Data: needs repeatable ETL validation checks, source refresh monitoring, and source-to-report exception routing.
- Revenue cycle and patient access: need defect signals that are aggregated and non-PHI.

## Artifact Type Decision

Selected artifact: non-web healthcare operations source-to-report assurance brief with reproducible Python, SQL checks, synthetic source files, generated outputs, and rendered evidence images.

Rejected alternatives:

- Generic dashboard: visually familiar, but weaker for this JD because it can hide whether ETL, source reconciliation, and metric definitions are correct.
- Web command center: attractive, but overbuilt for an entry-level Business Analyst I role and would shift attention from SQL/Python/Excel-style analytical evidence.
- Notebook-only analysis: reproducible, but less recruiter-readable than a README plus executive findings, output CSVs, SQL checks, and rendered images.

## Data Sourcing Plan

The project uses honest synthetic data because acute-care hospital operational, finance, and BI reporting extracts are not public in source-system form, and real patient or internal hospital records would be inappropriate. The synthetic source files are aggregated by department, date, month, source system, and stakeholder group. They intentionally exclude PHI, claims, patient-level records, and clinical outcomes.

## Decision Being Supported

Which source-to-report exceptions should be corrected before the next executive scorecard, and which recurring stakeholder asks should be converted into automation-ready governed extracts?

## Assumptions

- Metric thresholds are illustrative and documented in `analysis/analysis_plan.md`.
- Estimated reporting exposure is a prioritization proxy, not a claim of real dollars saved.
- ED wait-time and length-of-stay measures are synthetic operational proxies, not clinical outcome measures.
