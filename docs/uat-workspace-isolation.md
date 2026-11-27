# Workspace isolation acceptance scenario

Proposed manual UAT, not an executed test: open the public demo in two independent browser profiles. In profile A, change a synthetic record through an appropriate demo role; confirm it persists after refresh and role switching. In profile B, inspect the corresponding baseline record and confirm A's change is not visible. Do not use real personal data. Record the actual result, browser and date; investigate shared state if isolation fails.
