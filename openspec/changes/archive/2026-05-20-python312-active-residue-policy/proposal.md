# Proposal: Python 3.12 Active Residue Policy

---

## Why

The Python 3.12 epoch is ready, but active repository guidance still contained retired Python 3.6
and Pydantic 1 claims in accepted ADRs, data-platform docs, examples, and skill references. That
creates two recurring costs: agents keep rediscovering stale facts during long-run work, and strict
push can pass code while active design guidance still points back to retired support windows.

This change makes active epoch residue a machine-checked policy surface. Historical archives remain
historical, but current surfaces must not present Python 3.6 or Pydantic 1 as live guidance.

---

## What Changes

In scope:

- Extend the existing residue-boundary gate to scan active ADR, data-platform guide, blueprint,
  design-prep, examples, skills, package, tool, and githook surfaces.
- Add explicit Python 3.6 / py36 / Pydantic 1 active-residue markers.
- Keep active documentation scans narrow so generic historical words in ADR rationale do not create
  unrelated residue noise.
- Update active ADR, data-platform, example, and skill references to the Python 3.12-3.14 and
  Pydantic 2 epoch.

Out of scope:

- Rewriting archived OpenSpec history or release-history facts.
- Reintroducing compatibility wrappers, alias layers, or Pydantic 1 runtime support.
- Implementing target backend execution.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=python312-active-residue-policy; reuse=extend; change=full-scope residue
  proof must fail active-surface Python 3.6, py36, and Pydantic 1 support claims while preserving
  archived historical records; facet:lifecycle=validation,governance; facet:surface=cli,docs

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/`
    `boundaries/residue.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/policy/test_residue_boundary.py`
  - active ADRs under `docs/adr/accepted/`
  - `docs/guides/data-platform/governance-observability.md`
  - `examples/core/notebooks/README.md`
  - `skills/di-effect-ci-emulator-drift-triage/references/hosted_ci_drift_reference.md`
  - `openspec/specs/proof-baseline/spec.md`

- Operational risk:

  - The full-scope residue gate now sees more active prose. The implementation limits generic marker
    scans on active docs and adds targeted epoch markers so the check blocks stale runtime claims
    without turning ADR rationale into noise.
