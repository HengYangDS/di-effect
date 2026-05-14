# Proposal: Harden Decision Record Family Governance

---

## Why

ADR and DEC records already share a lifecycle model, but their tooling configuration was still split
across per-family modules and private artifact wiring. That made it possible for one family to gain
an index, generated map, or quality gate while the other drifted.

The repository needs one explicit decision-record family contract so ADR and DEC remain symmetric
without preserving obsolete local report surfaces such as `docs/adr/reports`.

---

## What Changes

In scope:

- Add a shared ADR/DEC family contract for metadata, generated artifacts, implementation links, and
  family layout.
- Add a `decision-family-symmetry` quality gate and wire it into policy.
- Add `di-effect docs decision refresh` as the authoring entrypoint for generated ADR/DEC indexes
  and dependency maps.
- Update ADR/DEC operating documentation to describe generated artifact refresh and symmetry
  enforcement.

Out of scope:

- Changing the meaning of any accepted ADR or DEC ruling.
- Reintroducing `docs/adr/reports` or any family-local report tree.
- Publishing task or integration branches.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-family-governance; reuse=extend; change=ADR and DEC
  decision-record families expose one shared family contract, a symmetry gate, and a generated
  artifact refresh command; facet:surface=docs,cli

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/decisions/record_family/`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/decisions/command.py`
  - `tests/unit/di_effect_tooling/docs/quality/test_decision_family_symmetry.py`

- Interfaces, migrations, or operational risks:

  - Decision authors use `di-effect docs decision refresh` or
    `di-effect docs check quality decision-artifacts --update-derived` for generated decision
    artifacts.
  - Policy now fails if ADR and DEC family surfaces drift or `docs/adr/reports` reappears.
