# Proposal: tox-surface-command-plane-cleanup

## Why

`tox.ini` is still an active matrix projection for `di-effect test tox-matrix`, but active runbook
guidance still exposed a bare `tox` command row. That leaks an implementation tool as a public
entrypoint and weakens the existing command-literal policy that requires the command-plane surface
outside the package-owned tox runtime.

---

## What Changes

- Replace the active RUN-98 command row with `di-effect test tox-matrix`.
- Extend command-literal policy coverage so Markdown command-table cells containing bare `tox` are
  rejected.
- Keep `tox.ini` as the internal matrix projection consumed by the tox-matrix runtime.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=tox-surface-command-plane-cleanup; reuse=extend; change=public tox
  matrix guidance and command-literal policy reject bare `tox` command-table cells while retaining
  `tox.ini` as an internal projection; facet:lifecycle=validation; facet:surface=docs,cli;
  facet:authority=repo-local

---

## Non-Goals

- Removing `tox.ini`.
- Changing tox envlist semantics.
- Changing `di-effect test tox-matrix` Docker execution behavior.
