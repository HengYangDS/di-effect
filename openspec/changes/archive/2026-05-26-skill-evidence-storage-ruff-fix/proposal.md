# Proposal: Skill Evidence Storage Ruff Fix

---

## Why

The skill evidence storage audit implementation used an explicit UTF-8 argument on
`str.encode(...)`. Under the active Python 3.12 strict Ruff baseline this is redundant and fails
`UP012`, so the change could not pass the same full policy lane required before remote publication.

The least-power fix is to keep the evidence storage behavior unchanged and align the implementation
with the active proof baseline.

---

## What Changes

In scope:

- Remove the redundant UTF-8 argument from the evidence storage tail-sample byte calculation.
- Document that strict Ruff modernization covers redundant default UTF-8 encode arguments.
- Validate the focused opportunity tests, skill reports, and changed-scope policy lane.

Out of scope:

- Changing evidence storage semantics.
- Adding a new parser dependency or storage projection.
- Creating a new skill, registry, or quality tool.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=strict-ruff-modernization; reuse=extend; change=strict Ruff
  modernization covers redundant default UTF-8 encode arguments in governed Python sources;
  facet:surface=cli

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/storage.py`

- Interfaces, migrations, or operational risks:

  - No CLI or report schema change.
  - The evidence storage audit computes the same UTF-8 byte length through Python's default
    `str.encode()` behavior.
