# Proposal: Guideline Route MECE Hardening

---

## Why

The guideline taxonomy already owns route steps, decision paths, reference paths, generated indexes,
and bundle order in one TOML surface. The current guide checker verifies route targets are declared
and point to decision/reference material, but it flattens route targets into a set before checking.

That loses two important route-shape defects:

- one decision page can be missing from the activation route while still being listed in the
  taxonomy and index;
- one route target or route step can be duplicated, making the activation route non-MECE.

This is a mechanism gap in the rule system itself. The fix belongs in the existing guide contract
checker, not in another guideline document.

---

## What Changes

In scope:

- Require every configured guideline decision path to appear in exactly one activation route step.
- Reject duplicate route step names.
- Reject duplicate route target paths across route steps.
- Add focused tests and an OpenSpec scenario for the route-shape contract.

Out of scope:

- Adding or removing guideline documents.
- Changing the rendered activation route content.
- Adding a second rules registry or route schema.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=guideline-route-mece; reuse=extend; change=the guide contract
  checker enforces unique route steps, unique route targets, and complete decision-path reachability
  from the existing guideline taxonomy owner; facet:surface=docs,cli,schema;
  facet:lifecycle=validation

---

## Impact

- Affected checker and tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`
  - `tests/unit/di_effect_tooling/repo/control_plane/checks/guidance/test_guide.py`

- Affected spec:

  - `openspec/specs/agent-surface-contracts/spec.md`

- Operational risk:

  - Future guideline taxonomy edits that add a decision page must route it deliberately before the
    guide contract passes.
