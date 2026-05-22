# Tasks: Optimize Policy Feedback Loop

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-22

---

## Change Preparation

- [x] 0.1 Confirm the root cause as fail-late policy ordering, split cached-profile authority, and
  stale evidence surfacing late.
- [x] 0.2 Route the change to `proof-lane-execution` and add delta spec coverage.
- [x] 0.3 Record cross-boundary design decisions for policy profiles, pre-push, local CI, and hosted
  CI templates.

---

## Implementation

- [x] 1.1 Add reusable policy profile environment sets and the `full-cached` profile.
- [x] 1.2 Front-load deterministic drift, evidence, formatting, and import-style checks in the
  policy triage group.
- [x] 1.3 Project strict pre-push, local full CI, and hosted GitHub/GitLab policy jobs through
  `--profile full-cached`.
- [x] 1.4 Refresh MCP service evidence inside the governed policy validation step.

---

## Validation

- [x] 2.1 Add focused tests for profile env sets, policy listing order, command builders, CI
  pipeline steps, and pre-push command planning.
- [x] 2.2 Run generated-artifact checks, focused tests, CI template checks, and changed-scope policy
  validation.
