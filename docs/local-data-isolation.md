# Local demo data isolation

For parallel reviewer sessions, start each local instance with its own fresh SQLite path via `PEEPSIQ_DB` and a distinct listening port. Clients connecting to the same local instance share its database. Do not enter real employee records. Stop the corresponding process before removing its disposable database and any associated SQLite sidecar files. Hosted browser workspace isolation is a separate mechanism and should not be inferred from local testing.
