# Executive Findings

This brief uses honest synthetic, aggregated hospital operations data to show how a Business Analyst I could validate a recurring source-to-report executive scorecard before leadership acts on it.

## What The Analysis Says

- 4,144 synthetic source rows were reconciled across operations, finance, BI reporting, refresh logs, stakeholder requests, and budget forecasts.
- 252 source-to-report KPI records were checked, with an overall exception rate of 17.9%.
- The highest-priority department in the decision queue is Emergency Department, with 11 exceptions and $1,075,762 in estimated reporting exposure.
- The largest forecast variance is Telemetry / encounters, at 8.9% versus forecast.
- 78 stakeholder requests were tagged as automation candidates, mostly around repeatable scorecard, SQL extract, and variance brief work.

## Recommendations

1. Resolve ED wait-time and encounter-count definition drift before the next executive scorecard because those metrics affect operational escalation and staffing interpretation.
2. Add automated source-to-report exception routing for finance-facing metrics above the 3.5% variance threshold, starting with net revenue and total expense.
3. Move recurring stakeholder requests into a governed extract queue with named metric definitions, owner review, and pass/fail checks before dashboard refresh.
4. Review forecast variance bands monthly with Finance, Operations, and IT/Data so budget variance, productivity, and utilization issues are separated from data defects.

## Caveats

The data is synthetic and aggregated. It does not contain PHI, claims, patient-level records, clinical outcomes, or Centinela internal data. The project demonstrates source-to-report methods, not an assessment of Centinela performance.
