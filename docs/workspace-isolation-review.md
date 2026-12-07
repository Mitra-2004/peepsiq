# Workspace isolation review

Open the recruiter demo in two separate browser profiles, using fictional records only. In profile A change a record, then switch demo roles and verify the edit survives. In profile B verify the corresponding record remains at its baseline. Reload A and verify persistence. Do not confuse role switching with production authentication: the demo intentionally allows simulated identities. Record deployment URL, date and actual results; this is a proposed manual review.

## Concurrent edit review

Open two tabs in the same browser profile. Load the same synthetic record before editing, then submit different changes from each tab. Check whether the second write detects stale state or explicitly reconciles changes; reload both tabs and compare the persisted result. Do not infer conflict protection merely from successful isolated-profile tests.

## Snapshot expiry review

The documented 30-day retention is measured from the last write. Review the expiry configuration and test with a controlled clock in a nonproduction environment, rather than changing the live workspace clock or waiting on real employee records. Check that reads alone do not extend retention if the documented policy is write-based.
