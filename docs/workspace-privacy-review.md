# Workspace privacy review

Use two separate browser profiles with synthetic records only. Modify a fictional employee in profile A, then open profile B and verify that its baseline is unchanged. Switch roles within A and confirm that the expected role-scoped view changes without discarding the workspace edit.

For local SQLite use, remember that clients connecting to the same local instance share the database. Use a fresh PEEPSIQ_DB path for isolated test runs.

Inspect browser network responses for data outside the selected role's scope. The demo role switch is not production identity management. Record observed results separately; this checklist is not evidence of a completed security audit.
