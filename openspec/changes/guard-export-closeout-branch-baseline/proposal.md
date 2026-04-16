# Proposal: Guard Export And Closeout Branch Baseline

- **ID**: `guard-export-closeout-branch-baseline`
- **Status**: active
- **Created**: 2026-04-15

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

## New Capabilities

None.

---

## Modified Capabilities

- `proof-lane-execution`: subject=promotion-baseline; reuse=extend; change=Require export and closeout lifecycle commands to verify `dev`, `master`, and `integration/dev` remain aligned before they mutate task or submit refs.

---

## Impact

- blocks lifecycle actions when `dev`, `master`, or `integration/dev` are out of sync
- keeps successful export and closeout behavior unchanged when the baseline is aligned
- reduces the chance of carrying branch drift into submit or closeout operations
