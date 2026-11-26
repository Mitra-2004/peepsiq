# PeepsIQ Power BI report

Open **PeepsIQ.pbip** in a recent version of **Power BI Desktop for Windows**. Keep the .pbip file and both companion folders together. If the report opens before its import tables are populated, select **Home → Refresh**. The synthetic data is embedded in the model, so you do not need a CSV path, credentials or an external data connection.

| Page | What to explore |
|---|---|
| Executive HR Overview | Latest selected-period headcount, exits, turnover, retention and payroll variance, with prior-month headcount and a department scorecard. |
| Recruitment and Talent Acquisition | Application cohorts, hiring conversion, time to hire, sources, stages and requisition performance. Click a chart category to filter the requisition table. |
| Workforce and Attrition Intelligence | Headcount movement, department exits and recorded exit types. |
| Compensation and Attendance | Payroll vs budget, overtime, absence and departmental variance in synthetic INR. |
| Performance and Employee Engagement | Reviews, ratings, goal completion and training completion by department and quarter. |
| Department Detail | Right-click a department in the executive scorecard and choose **Drill through → Department Detail**. This page is hidden from the ordinary report navigation. |

Use the period and department dropdowns to change scope. Hover over chart points for contextual measures. Executive snapshot cards use the latest selected month. The recruiting measures count applications by application month, while ratings and training count reviews by review month.

## Reconciliation

For November 2026 with no department filter, expect **519 active employees**, **0 hires**, **6 exits**, **1.1% turnover**, **98.9% retention**, **1.7% absence**, **INR 49,735,000 payroll** and **INR 810,000 payroll variance**. These match the clean synthetic web workspace and the Excel Executive MIS. Snapshot and application-cohort hiring measures have different grains.

The report definition passed Microsoft JSON schema validation. The semantic model relationships, field bindings and representative embedded values passed offline checks. Opening, refreshing, rendering and using interactions in Power BI Desktop still require Windows runtime verification. This is an editable source project. A published Power BI Service URL is not included.
