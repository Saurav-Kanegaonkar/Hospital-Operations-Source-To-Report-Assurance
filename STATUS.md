# Status

Status: complete

## Current Artifact

The repository contains a reproducible healthcare business-systems source-to-report assurance brief with synthetic source CSVs, SQL validation logic, Python generation and analysis scripts, generated output tables, rendered evidence PNGs, data dictionary, discovery brief, and executive findings.

## Reproducibility

Commands run successfully:

```bash
python3 scripts/generate_synthetic_sources.py
python3 scripts/run_analysis.py
```

Latest run generated 4,144 synthetic source rows, 252 reconciled KPI records, a local SQLite evidence database, six analytical CSV outputs, one JSON summary, and three rendered evidence images.

## Evidence Images

- `docs/images/source_to_report_exception_rates.png`
- `docs/images/operational_volume_variance_heatmap.png`
- `docs/images/executive_decision_queue.png`

## Notes

No local web server or deployment is required because this is a non-web analytical artifact. The data is synthetic, aggregated, non-PHI, and designed only to demonstrate source-to-report QA, forecasting variance review, operational KPI variance, governance documentation, and automation-ready reporting outputs.
