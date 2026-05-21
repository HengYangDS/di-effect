# Proposal: Skill Relation Proof Strength

---

## Why

The skill portfolio now has required relation coverage, but high-risk `may_coactivate` pairs can
still remain only declared rather than behaviorally demonstrated. Composition cases also need a
lightweight quality guard so proof rows do not become decorative assertions detached from their
primary skill owner.

---

## What Changes

In scope:

- Add primary-owned composition cases for the currently recommended `may_coactivate` gaps.
- Warn when composition or conflict proof cases live outside their declared primary owner suite.
- Warn when composition or conflict acceptance text does not state the primary/supporting or
  primary/conflict boundary.
- Preserve activation contracts as the relation authority and
  `.config/tooling/repo/skill_proofs.yaml` as the single proof ledger.

Out of scope:

- Add a second relation registry.
- Execute proof prompts.
- Make recommended relation warnings fail closeout gates.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-relation-proof-strength; reuse=extend;
  change=`skill-proof` and `skill-scan` SHOULD expose primary-suite mismatches and weak
  relation-boundary acceptance while recommended coactivation gaps close through primary-owned
  composition cases; facet:surface=skills,cli; facet:lifecycle=validation;
  facet:authority=repo-local

---

## Impact

- Affected code and tests:

  - `.config/tooling/repo/skill_proofs.yaml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/case_validation.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/contract.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_proof_composition.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_proof_relation_coverage.py`
  - `tests/unit/di_effect_tooling/repo/control_plane/runtime/test_sessions.py`

- Interfaces, migrations, or operational risks:

  - Proof-strength findings are warning-only and structural.
  - Relation coverage remains derived from activation contracts, not the proof ledger.
