# PeepsIQ Power BI

Open [the editable report project](power-bi/README.md) for setup, five report pages, and a department drill-through page. The model holds its own synthetic snapshot in Power Query partitions. It uses separate relationship paths from Month and Department to workforce, recruiting, attendance and reviews, with a company-grain snapshot to keep official totals distinct from department rollups.

- [Build script](build_power_bi.py) regenerates the project from the repository's CSV snapshot.
- [Verification script](verify_power_bi.py) checks relationship keys, field bindings, report structure and November 2026 Excel reconciliation. Use the optional `--schemas` switch with `jsonschema` installed to validate all schema-bearing report definitions.
- [Monthly source](monthly-kpis.csv) and [original DAX handoff](power-bi-measures.dax) remain available for standalone reference. The report's implemented DAX lives in its semantic model.

The project contains native visuals and editable PBIR, with slicers, chart tooltips and cross-filter interactions defined. Microsoft schema validation and offline reconciliation passed. Windows Power BI Desktop rendering, refresh and interaction playback remain unverified.
