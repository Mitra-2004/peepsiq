# Isolated local UAT

Use synthetic records only. Do not point acceptance tests at a production employee database.

1. Create a fresh virtual environment and install requirements from the repository root.
2. Set PEEPSIQ_DB to a new writable SQLite file before launching uvicorn. Keep this file separate from the normal demo database.
3. Open the local demo, switch roles and check that role-scoped employee records and approvals behave as documented.
4. Run the README acceptance command separately without PYTHONOPTIMIZE. Review tests/api-evidence.json before committing any generated changes.
5. Stop the local server before removing the disposable database. Preserve the evidence only if it is needed for review.

Record the commit SHA, Python version, test date and failures when sharing results. This procedure does not certify hosted Vercel persistence or Power BI rendering.
