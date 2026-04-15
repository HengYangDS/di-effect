## Why

`export_submit_branch` and `closeout_task_branch` could still proceed while the local promotion
baseline had drifted, even though the repository contract requires `dev`, `master`, and
`integration/dev` to stay aligned before further lifecycle actions continue.

---

## What Changes

- add one shared promotion-path guard that validates the primary baseline before export or closeout
- call that guard from both export and closeout entrypoints so baseline drift fails early
- extend targeted regression coverage for both the integration helper and closeout helper paths

---

## Impact

- blocks lifecycle actions when `dev`, `master`, or `integration/dev` are out of sync
- keeps successful export and closeout behavior unchanged when the baseline is aligned
- reduces the chance of carrying branch drift into submit or closeout operations
