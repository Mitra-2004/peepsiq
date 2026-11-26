# PeepsIQ HR technology implementation

**Client scenario** · Asterline Services, a fictional Indian business services company  
**Author** · Ved Khairnar  
**Reporting snapshot** · 26 November 2026

## Business requirements

Asterline coordinates recruiting in spreadsheets and email. HR rekeys accepted hires, managers approve leave in messages, finance receives inconsistent payroll extracts, and employees ask HR to confirm basic details. The project consolidates employee records and approval evidence and supplies a repeatable integration and reporting model.

| ID | Requirement and acceptance criterion | UAT |
|---|---|---|
| R-01 | Restrict employee profiles to self, direct reports or administrator scope. Redact individual compensation outside authorized operations. | 01, 05 |
| R-02 | Reproduce executive HR metrics and reconcile web totals with SQL. | 02, 11 |
| R-03 | A valid hire creates one employee, an onboarding request and a checklist together. | 03, 10 |
| R-04 | Route requests with decision evidence, role order, deadlines and one final deduction. | 04, 06 |
| R-05 | Record dated employment updates and separation evidence. | 05 |
| R-06 | Preview legacy CSV and Excel, validate references and report accepted and rejected rows. | 07 |
| R-07 | Reconcile downstream feeds and log failures and retries. | 08 |
| R-08 | Assign and resolve HRIT incidents with cause and evidence. | 09 |
| R-09 | Open a recruiter walkthrough and reach real working pages. | 10 |
| R-10 | Reconcile nine November Excel formulas against seed data. | 11 |
| R-11 | Verify five Power BI pages, measures and drill-through. Pending. | 12 |
| R-12 | Approve public release and verify hosted write and permission paths. Passed. | 13 |

The People Operations lead owns the employee master and acceptance. Talent Acquisition owns candidate stages. Finance owns payroll feed reconciliation. HRIT owns configuration and incidents. Managers own scoped decisions.

## AS-IS and TO-BE

~~~mermaid
flowchart TD
  A["Recruiting spreadsheet"] --> B["Offer accepted"]
  B --> C["HR rekeys employee"]
  C --> D["Finance waits for extract"]
  E["Employee emails request"] --> F["Manager responds in email"]
  F --> G["HR updates balance spreadsheet"]
  D --> H["Monthly manual reconciliation"]
  G --> H
~~~

~~~mermaid
flowchart TD
  R["ATS stage change"] --> T["Hire transaction"]
  T --> E["Employee master"]
  T --> C["Onboarding checklist"]
  S["Employee self-service"] --> W["Approval engine"]
  W --> Q{"Final decision"}
  Q -->|Approve| L["Apply business rule"]
  Q -->|Reject| H["Record decision"]
  L --> H
  E --> P["Reconciled payroll feed"]
  H --> A["Audit and reporting"]
  C --> A
~~~

## Functional requirements and design

| Area | Trigger | Rule and resulting state |
|---|---|---|
| Master data | HR creates employee or candidate is hired | New ID is unique, department exists, date falls within reporting horizon, CTC is nonnegative. Creates leave balance. |
| Transfer and promotion | HR edits or Transfer is approved | Transfer updates department and lead together. Title changes represent promotions. Date cannot predate joining or a newer change to the same field. |
| Recruiting | HR saves applicant transition | Advance one stage or close as Rejected/Withdrawn. Reopen into Applied. Hire writes employee, checklist and request together. |
| Leave | Employee files a request | Check balance at submission and before deduction. Admin may shorten routing under a day threshold. Final decision and balance update commit together. |
| Requisition and offer | Manager or HR files request | Final requisition approval opens a requisition. Offer approval advances an interview-stage applicant. HR may also manage those stages directly. |
| Employee changes | Profile change or Transfer approved | Writes effective-dated location or department and manager. |
| Lifecycle | Onboarding or Offboarding approved | Creates checklist if absent. Separation records effective date and classification. |
| Verification | HRIT approves a verification | Marks joining-document verification task complete where present. Decision is logged. |
| Service desk | Ticket opened or resolved | Due date comes from priority. Closure requires root cause and resolution. |

New requests retain the approval sequence and deadline they were submitted under. Approval events are appended. Employee records materialize the latest values and retain old/new effective values for audit. Historical reporting groups by current department assignment.

## System specification and architecture

~~~mermaid
flowchart TD
  U["Four demo roles"] --> UI["Browser workspace"]
  UI --> API["FastAPI with signed demo session"]
  API --> DB["SQLite employee master"]
  DB --> ATS["Recruiting and workflows"]
  DB --> FEED["Attendance and payroll feeds"]
  DB --> LOG["Audit and incidents"]
  DB --> KPI["SQL KPI snapshots"]
  KPI --> EX["Excel MIS and Power BI inputs"]
  DB --> ML["Offline synthetic model"]
  ML --> UI
~~~

| Concern | Implemented behavior |
|---|---|
| Storage | Foreign keys, uniqueness and numeric constraints. Transactions cover workflow decisions, employee writes, hire, migration and integration. |
| Hosted isolation | Browser-scoped private Vercel Blob snapshots persist synthetic edits across role switches and server restarts. Conditional writes prevent concurrent overwrites. |
| API | Same-origin JSON with endpoint catalog at /docs. CSV and Excel uploads are limited to 2 MB and 1,000 rows. |
| Access | Role selection creates an expiring signed HTTP-only cookie. API applies role and record scope. The session is designed for synthetic demo use. |
| Audit | Records actor role, action, target and timestamp. Approval decisions also store actor identity and note. |
| Data quality | Runtime counts for invalid foreign keys, duplicate IDs and missing managers. |
| Date semantics | Simulated HR date fixed at 26 November 2026. Audit timestamps come from the server clock. |

~~~mermaid
erDiagram
  DEPARTMENT ||--o{ EMPLOYEE : employs
  DEPARTMENT ||--o{ REQUISITION : opens
  REQUISITION ||--o{ CANDIDATE : receives
  CANDIDATE ||--o{ INTERVIEW : schedules
  EMPLOYEE ||--o{ HISTORY : records
  EMPLOYEE ||--o{ ATTENDANCE : accumulates
  EMPLOYEE ||--o{ REVIEW : receives
  EMPLOYEE ||--o{ REQUEST : submits
  WORKFLOW ||--o{ REQUEST : configures
  REQUEST ||--o{ APPROVAL : logs
  EMPLOYEE ||--o{ TASK : owns
  EMPLOYEE ||--o{ INCIDENT : raises
  EMPLOYEE ||--o{ PAYROLL_EXPORT : feeds
~~~

## Role permissions

| Permission | Employee | People Manager | HR Administrator | HRIT Administrator |
|---|---|---|---|---|
| Employee records | Self | Self and Engineering direct reports | All with compensation | All with compensation excluded |
| Payslip | Own illustrative slip | — | Payroll analytics and employee CTC | Payroll integration extract |
| Recruiting | — | Requisition request | Operate candidate pipeline | — |
| Requests | Own eligible types | Team and own eligible types | Company calls and assigned stages | Verification and assigned stages |
| Workflow configuration | — | — | — | Edit stage sequence and deadlines |
| Migration and integration | — | — | — | Preview, commit, export and retry |
| Incidents | Own | Own | All and triage | All and triage |
| Audit | — | — | — | Control Centre audit |

## Enterprise HCM mapping and fit–gap

| Capability family | Fit in PeepsIQ | Gap |
|---|---|---|
| SuccessFactors Employee Central, Workday HCM, Oracle Fusion HCM | Master data, cost centres, hierarchy, history and self-service | Position objects, SSO, point-in-time organization and enterprise permissions |
| SuccessFactors Recruiting, Workday Recruiting, Oracle Recruiting | Requisitions, pipeline, interview feedback, offers and hire handoff | Resume attachments, calendar integration, position budgets |
| SuccessFactors Onboarding | Lifecycle requests, tasks and verification | Signatures, document retention and provisioning |
| SuccessFactors Performance & Goals | Review, goal and learning summaries | Goals authoring, review cycles and skills plans |
| HR administration | Workflow routes/deadlines, leave condition, audit, import and sync history | User provisioning, permission editing, outbound notifications and scheduling |
| People analytics | SQL, Excel MIS, browser metrics and Power BI inputs | Verified Power BI report and governed warehouse |

These are conceptual comparisons. PeepsIQ uses original workflows and simulated feeds.

## Integration and migration design

| Feed | Mapping | Rule and recovery |
|---|---|---|
| ATS handoff | Candidate + requisition → employee/request/task | Candidate links to generated employee ID. Role and department come from requisition. Repeat saves cannot duplicate the hire. |
| Attendance JSON | Simulated feed → monthly attendance | Employee ID + month upsert. Scheduled 1–31, absent ≤ scheduled, overtime 0–200. Invalid runs retain a retryable payload. |
| Payroll | Employee master → payroll staging → CSV | One active employee-month. Annual CTC ÷ 12 rounded down to INR. Recreates current month transactionally. |
| BI | HRIS and ATS → monthly KPI snapshots | Month and department grain. Department 0 is the company total. |

Legacy columns map Staff Number → ID, Full Name → name, Team → department, Role → title, Start Date → joined, Annual CTC → annual_ctc. ID is uppercased. Dates accept ISO or day-first notation. Departments match by name or numeric ID. Preview leaves the database unchanged. Commit revalidates and inserts clean rows only. Sample files contain one valid record, one unknown department and one repeated ID.

| Table | Grain and key fields |
|---|---|
| departments | Department, cost centre and monthly INR budget |
| employee | Employee ID, department, manager, joined, exited, role, annual CTC and satisfaction |
| history | Employee, effective date, field, old value and new value |
| requisition / candidate | Requisition ID and application ID, with application stage, dates and recruiting spend |
| attendance / review | Employee and month, attendance totals and review/training measures |
| workflow / request / approval | Configuration, request snapshot and staged actions |
| task / incident | Employee lifecycle task or service ticket |
| integration / audit | Simulated feed run or application event |
| payroll_export | Employee month, illustrative gross INR |

## KPI policy

| Metric | Definition |
|---|---|
| Closing headcount | Joined by cutoff. Exit is blank or after cutoff. |
| Opening headcount | Joined before month start. Exit is blank or on/after month start. |
| Turnover | Month exits ÷ average of opening and closing headcount. |
| Retention | Opening cohort still active at close ÷ opening cohort. |
| Time to hire / fill | Mean hire date minus application date / requisition opened for selected month’s applicants hired by close. |
| Cost per hire | Attributed spend of current period’s applicant cohort ÷ period-cohort hires. |
| Offer acceptance | Period-cohort hires ÷ period-cohort dated offers by cut-off. |
| Recruitment conversion | Period-cohort hires ÷ applications in the same month. |
| Absenteeism | Recorded absent days ÷ scheduled days in monthly attendance facts. |
| Payroll variance | Truncated monthly CTC proxy less monthly departmental budget. Company and independently rounded departmental totals may differ slightly. |

Zero denominators and missing dates return unavailable. Payroll calculations are illustrative.

## Configuration, SOP and user training

1. In Control Centre choose a workflow. Set the approver sequence and deadline. Set Leave threshold to 0 to require all configured stages. Submit a test request and inspect assignments as each role.
2. Preview migration and reconcile error results. Correct rejects in the source. Import valid rows and confirm accepted IDs and integration records.
3. For an attendance issue, confirm employee ID, month and scheduled days. Retry or submit corrected data and check the audit. Record escalation in Service desk when needed.
4. Move an applicant through the pipeline. Verify the linked employee and tasks after hiring. For separation, inspect the final classification and checklist following approval.
5. Run payroll and reconcile the exported row count to active headcount. Inspect any variance before interpreting the feed.
6. Use the three-minute walkthrough to train recruiters and demonstrate employee and manager views.

## Transformation business case and cutover

| Phase | Task | Owner and evidence |
|---|---|---|
| Discover | Inventory source files and identify authoritative keys. | HR and Finance sign off on mapping and KPI semantics. |
| Configure | Check manager hierarchy, approvals and routing exceptions. | HRIT reviews fit-gap and business rules. |
| Rehearse | Back up data, validate and reconcile rejects, run payroll in parallel. | Finance checks the active count and extract deltas. |
| Cut over | Freeze legacy edits, load clean data, reconcile and open pilot access. Restore the frozen extract and backup if mandatory controls fail. | HR reviews cutover and access evidence. |
| Stabilize | Monitor integrations and backlogs, train managers and support employees. | HRIT owns incidents, remediation and handover. |

Expected benefits are fewer duplicate records, shorter reconciliation and better traceability. The demo measured data and test outcomes only. A pilot would establish baselines for duplicate incidents, approval elapsed time and reporting preparation time. Key risks include misassigned managers, point-in-time reporting gaps, source quality and public demo isolation.

Release gaps include external HCM connections, statutory payroll, user provisioning, full position management, outbound integrations and notifications, and complete performance workflows. Excel includes tables, filters, formulas, a chart and date selector. Native Excel PivotTables, slicers, VBA and Power Query and Power BI report interactivity remain pending.
