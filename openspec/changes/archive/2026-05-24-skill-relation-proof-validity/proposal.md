# Proposal: Skill Relation Proof Validity

---

## Why

Skill relation coverage is only useful when it is backed by valid proof evidence. The current
relation coverage projection indexes raw `composition_activation` and `conflict_resolution` fields
before evaluating the proof case, so a weak, warning, or failing relation case can still make a
declared relation appear covered.

This violates the first-principles boundary between contract and evidence: the activation contract
declares what relations are allowed, but only a passing proof case should satisfy relation coverage.

---

## What Changes

In scope:

- Require relation coverage to count only proof cases that pass static proof validation.
- Add a focused regression test where a weak relation proof no longer covers a required relation.
- Add an `agent-surface-contracts` scenario for relation coverage validity.

Out of scope:

- No activation contract relation changes.
- No new proof ledger, skill directory, registry, or eval surface.
- No change to prompt execution semantics; this remains static proof validation.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-relation-proof-validity; reuse=extend; change=relation
  coverage accepts only passing composition/conflict proof cases as coverage evidence;
  facet:surface=skills

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/relation_coverage.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/report.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_proof_relation_coverage.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing clean relation proofs should remain covered because current retained relation cases
    pass static validation.
  - Invalid future relation proof cases will still surface their case findings, and relation rows
    will remain uncovered until valid proof evidence exists.
