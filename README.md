# PeepsIQ | People. Data. Intelligence.

PeepsIQ is an original HR technology portfolio demo by Ved Khairnar. It follows Asterline Services, a fictional Indian company moving employee records, hiring and approvals out of spreadsheets. The demo connects everyday HR activity to HRIS configuration, integrations, data quality and reporting.

![Dark PeepsIQ recruiter landing page and its interactive workforce preview](docs/screenshots/recruiter-demo.png)

## Live demo

[peepsiq.vercel.app](https://peepsiq.vercel.app/) is the public Vercel deployment. Choose **Enter recruiter demo** to start, or open a guided workflow for hiring, leave approval or legacy migration. The public preview uses aggregate values from the synthetic baseline. Dark mode is the default, with an optional light theme. Each browser has an isolated synthetic workspace. Role switching preserves edits within that workspace. Saved snapshots expire after 30 days without a write.

## Run

~~~sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
~~~

Open http://127.0.0.1:8000 and enter the recruiter demo. The first start seeds 600 employee records and 1,500 applications across 10 departments. Select HR Administrator, HRIT Administrator, People Manager or Employee from the demo switcher. The guided walkthrough is on the landing page. The interactive API catalog is at /docs.

SQLite persists local edits. To restore seed state, use PEEPSIQ_DB with a fresh file path. Keep app data synthetic. Demo role selection intentionally lets reviewers simulate four identities. A local instance shares its data with clients that connect to it. The public frontend uses private Vercel Blob snapshots with a signed browser workspace cookie and conditional writes. Production HR identity integration and provisioning remain outside the demo.

## Deliverables

| Content | Path |
|---|---|
| HRIS, ATS, self-service, integrations and control centre | app.py, web/, schema.sql |
| SQL analytics and PostgreSQL reference DDL | queries.sql, postgresql.sql |
| Reproducible synthetic data and model | seed.py, model.py, data/ |
| HR MIS workbook and UAT workbook | docs/PeepsIQ-HR-MIS.xlsx, docs/PeepsIQ-UAT.xlsx |
| Consulting documentation and career material | docs/implementation.md, docs/career-material.md |
| Executive brief and management review | docs/executive-brief.pdf, docs/management-review.pptx |
| Screenshots and test evidence | docs/screenshots/, tests/ |
| Editable Power BI project, snapshot and DAX | [bi/power-bi](bi/power-bi/README.md) |
| Deployment preparation | Dockerfile, .env.example |

## How the pieces fit together

~~~mermaid
flowchart LR
    Recruiter[Recruiting] --> HRIS[Employee master]
    HRIS --> Workflow[Lifecycle tasks and approvals]
    HRIS --> Integration[Payroll and attendance feeds]
    Workflow --> Audit[HRIT audit log]
    Integration --> Audit
    Integration --> Reporting[Workforce reporting]
~~~

Headcount counts active employees at period end. Turnover uses exits over average headcount. Absenteeism uses absent days over scheduled days. The same period logic powers the public workforce preview and the role-scoped dashboard. See the implementation playbook for the full formulas and the Excel workbook for reconciliation.

## Reproduce checks

~~~sh
python -m pip install httpx pandas scikit-learn
PYTHONPATH=. python tests/verify.py
python model.py
npm run check
~~~

Run the acceptance script without Python's `-O` flag or `PYTHONOPTIMIZE`, because its checks use `assert`. It creates a temporary SQLite database and rewrites `tests/api-evidence.json` with the current results; inspect that file before committing any generated evidence. A failing case produces a nonzero exit status. Cases share the temporary database and run in sequence, so later failures may be consequences of an earlier failure.

The test verifies employee scope, analytics, candidate handoff, approval order, employee history, migration, integrations and ticket resolution on a temporary database. The browser smoke script is available for an environment with Chromium and Playwright. See the acceptance summary for the interactions verified in this release. For Docker, mount a writable directory at /var/lib/peepsiq and expose port 8000. Container deployment was not tested. The public Vercel release passed hosted smoke tests for access, persistence, recruiting, leave, import and payroll.

The SQLite and PostgreSQL schemas are distinct. PostgreSQL DDL is supplied for porting, with application queries and runtime use verified only on SQLite. Power BI is supplied as an editable PBIP project. Its report schemas, model bindings and KPI reconciliation passed offline validation. Desktop rendering and publication, and native Excel pivot/slicer features, remain unverified. All operational data and compensation figures are fictional and the attrition model has no role in employment decisions.

## Additional workspace acceptance scenarios

- [Browser workspace isolation](docs/workspace-isolation-checks.md)
- [Snapshot expiry boundaries](docs/snapshot-expiry-checks.md)

- [Workforce reporting reconciliation](docs/reporting-reconciliation-checks.md)

- [Synthetic workspace privacy review](docs/workspace-privacy-review.md)

Additional manual procedures: [turnover denominator review](docs/turnover-denominator-review.md) and [workspace isolation review](docs/workspace-isolation-review.md).

## Workspace isolation review

To manually check the public demo's isolation, open two separate browser profiles, make a fictional workspace edit in the first, and verify that the second still displays its own baseline. Within the first profile, switch roles and verify that the edit persists where the selected role permits access. Do not use actual employee records. This is a proposed regression check, not a newly executed test.
