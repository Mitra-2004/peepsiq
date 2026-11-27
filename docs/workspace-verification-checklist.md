# Workspace isolation acceptance checklist

These are proposed manual checks, not recorded passing tests. Use fictional records only.

1. Open the public demo in two independent browser profiles. Record baseline totals in both.
2. Make a recognizable synthetic employee edit in profile A. Reload A and verify persistence. Reload B and verify its baseline is unchanged.
3. Switch between available demo roles in A and verify that data persists while permitted views change. Do not interpret the role switcher as production identity authentication.
4. Close and reopen A using the same browser profile. Check persistence; repeat in a fresh profile and confirm independent state.
5. Record browser, deployment URL, UTC timestamp, expected and actual result for each case. Do not record cookies or personal data in screenshots.

If a check fails, record reproduction steps and investigate before claiming workspace isolation.
