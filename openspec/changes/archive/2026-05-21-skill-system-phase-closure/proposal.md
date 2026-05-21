# Proposal: Skill System Phase Closure

---

## Why

The skill portfolio now has a central activation contract, proof ledger, coverage matrix, and
relation report, but the remaining system gaps are about mechanism effectiveness:

- required `supports` relations can still remain unproved;
- `may_coactivate` relations are visible but high-risk pairs are not prioritized;
- retained evidence can mention routing near-misses or stale skill decay without a precise bounded
  signal;
- closeout can be clean without proving that proof backlog projection has the right granularity.

The system needs one more small upgrade that keeps SSOT simple: activation contracts remain the
relation authority, proof suites remain the behavior ledger, and scanners project only actionable
signals.

---

## What Changes

In scope:

- Add parent-owned composition proof cases for shared OpenSpec action skills so their `supports`
  relation to `di-effect-openspec-governance` is covered.
- Add proof priority to relation coverage rows: `required`, `recommended`, or `optional`.
- Recommend proof backlog only for high-risk `may_coactivate` pairs derived from activation contract
  fields.
- Project recommended relation findings through `skill-proof-sync` without turning them into
  closeout blockers.
- Mine routing correction, wrong-skill trigger, activation miss, stale skill, and drift phrasing as
  bounded meta-skill evidence.
- Update skill portfolio guidance so relation proof semantics and evidence mining remain
  discoverable without adding another registry.

Out of scope:

- Creating per-skill eval files or relation side registries.
- Replacing `.config/tooling/repo/skill_activation_contracts.toml` as relation SSOT.
- Making every `may_coactivate` relation proof-required.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-proof-relation-priority; reuse=extend;
  change=`skill-proof` MUST classify declared relations by proof priority, clear required OpenSpec
  action support gaps, and project high-risk `may_coactivate` proof recommendations without
  duplicating activation contract authority; facet:surface=skills,cli; facet:lifecycle=validation;
  facet:authority=repo-local
- `agent-surface-contracts`: subject=skill-evidence-meta-signals; reuse=extend; change=`skill-scan`
  MUST map routing near-miss and skill decay wording into the bounded meta-skill taxonomy so skill
  evolution discovers mechanism gaps without open-ended meta categories; facet:surface=skills,cli;
  facet:lifecycle=validation; facet:authority=repo-local

---

## Impact

- Affected code and tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/relation_coverage.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/report.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/sync.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_proof_relation_coverage.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_command.py`

- Affected governance:

  - `.config/tooling/repo/skill_proofs.yaml`
  - `skills/README.md`
  - `skills/di-effect-skill-portfolio-governance/SKILL.md`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`

- Operational risk:

  - `skill-proof` reports more relation metadata.
  - `skill-proof-sync` may project warning-only relation backlog rows for high-risk coactivation.
