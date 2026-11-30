# Workspace snapshot expiry checks

The documented retention rule is 30 days without a write. In a disposable test environment with a controllable clock, check a snapshot just before the expiry boundary and after it. Confirm reading does not silently extend the write-based lifetime and that a successful write resets the reference time. Check that an expired snapshot cannot expose another workspace's data. Record actual outcomes; do not wait 30 days or alter production timestamps to run this test.
