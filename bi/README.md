# Power BI authoring inputs

The interactive Power BI report remains pending. This folder includes a prepared snapshot and DAX calculations for authoring and verification.

Import monthly-kpis.csv as Monthly KPI and the source CSVs from data. Make department IDs and counts whole numbers, measures decimal or currency as applicable, and employee and candidate dates type Date. Add department 0 as Company to the reporting department dimension before relating it to the monthly snapshots. Relate department to employee and requisition, employee to attendance and review, and requisition to candidate. Use single-direction filtering from dimension to fact. Keep the executive KPI visual at one month and one reporting department at a time.

| Page | Visuals and interactions |
|---|---|
| Executive HR Overview | Headcount, turnover, retention and variance KPIs. Time trend by month and department visual with links to workforce. |
| Recruitment and Talent Acquisition | Pipeline by stage and source, conversion and time-to-hire. Detail by requisition. |
| Workforce and Attrition Intelligence | Active workforce over time, departures by exit type and department. Drill-through department. |
| Compensation and Attendance | Department payroll and budget variance, monthly absence and overtime by department. |
| Performance and Employee Engagement | Training completion, review scores and goal completion by department and quarter. |

Return KPI values using 0.0% precision for rates. Verify November 2026, Company headcount 519, hires 0, exits 6, turnover 1.1%, retention 98.9%, absence 1.7%, time to hire blank, payroll INR 49,735,000, variance INR 810,000. These figures correspond to the seed, before any session changes.
