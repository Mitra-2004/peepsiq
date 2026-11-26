# PeepsIQ career material

**ATS-friendly title**  
PeepsIQ | HRIS, HR Operations and Workforce Analytics

**Résumé description**  
Built a standalone HR technology demo covering recruiting, employee records, approvals, migration and HR reporting.

- Linked a six-stage recruiting pipeline with employee creation, onboarding requests and checklists in a single database transaction.
- Implemented four demo roles, configurable approvals, CSV and Excel migration, and audited attendance and payroll integrations.
- Generated 600 employee records and 1,500 applications across 10 departments. Reconciled nine Excel figures with the SQL-derived snapshot and tested hire-to-retire workflows.

**Skills**  
HRIS, ATS, employee master data, onboarding and separation, data migration, reconciliation, UAT, Python, FastAPI, SQL, Excel MIS, Scikit-learn.

**LinkedIn description**  
PeepsIQ follows a fictional Indian services company from recruiting and onboarding through leave approvals, employee record changes and payroll data exchange. The demo brings together four role experiences, HRIT administration, SQL analytics, an Excel MIS and documented acceptance evidence.

**GitHub description**  
HRIS demo with recruiting-to-onboarding automation, approvals, legacy migration, reconciliation and workforce analytics.

**Portfolio description**  
Hire a candidate, file and approve leave, import a legacy roster and inspect a payroll sync in one demo.

**30-second introduction**  
I’m a third-year Computer Engineering student at I²IT. I built PeepsIQ to demonstrate how an HR technology implementation works from recruiting into HRIS and onboarding. I added approval workflows and migration tools, tested role access and verified that Excel metrics match the SQL-backed data.

**Two-minute explanation**  
Asterline Services is a fictional services company. Its spreadsheets and email approvals create delays and duplicate work. I converted those problems into requirements and built a FastAPI and SQLite demo. A valid hire creates the employee, onboarding request and checklist in one transaction. Final leave approval updates the balance and request status together.

The Control Centre lets an administrator change routes, validate a legacy workbook and reconcile payroll or attendance data. I tested wrong-role approval, duplicate imports and invalid attendance inputs along with normal cases. The reporting layer generates consistent seed metrics for web and Excel. I also published a synthetic attrition model evaluation, including its weak held-out performance and usage limits.

## Questions to prepare

**How did you handle migration errors?** Preview maps columns and validates IDs, dates and departments. Commit revalidates in a transaction and reports each rejected line.

**What prevents duplicate hires or leave deductions?** The server checks the current candidate or request state under a write transaction. Unique keys prevent duplicate employee IDs. Leave balance and final approval are committed together.

**How did you handle compensation visibility?** The API applies role and employee scope. It removes employee CTC and associated history outside HR profiles except for dedicated, restricted integration output and the own-record illustrative payslip.

**How do you define turnover and retention?** Turnover divides period exits by average opening and closing headcount. Retention divides remaining opening-cohort members by the opening cohort.

**What did the ML evaluation show?** Held-out AUC was 0.548 on synthetic data, which is weak. Its purpose is to show evaluation and explanation. Employment workflows rely on human decisions.

**What would you add for an enterprise release?** Identity integration, tenant isolation, managed database backups and migrations, dynamic identity routing and full business UAT.
