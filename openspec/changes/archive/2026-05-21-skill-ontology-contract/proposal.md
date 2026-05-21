# Proposal: skill-ontology-contract

---

## Why

The tracked skill portfolio had two forms of drift:

- Skill names mixed workflow, task, diagnosis, and governance semantics without a single ownership
  ontology.
- Activation coverage, composition rules, retired names, and eval posture were enforced by separate
  conventions instead of one machine-readable contract.

Tao alignment requires one subject to have one owner. The seven planes are useful audit views, but
they must not become competing ownership axes.

---

## What Changes

In scope:

- Rename tracked skills to subject-owned, operation-specific names.
- Upgrade `.config/tooling/repo/skill_activation_contracts.toml` to version 2 with `subject`,
  `operation`, `authority`, `lifecycle`, `may_coactivate`, `supports`, `excludes`, and retired-name
  denylist fields.
- Enforce primary-owner uniqueness, action-parent support, relation-target validity, declared
  overlap, and retired-name residue checks.
- Project activation-contract issues into skill opportunity/eval surfaces.
- Extend skill evals with composition and conflict-resolution cases.
- Update docs, skill interfaces, tests, and generated skill artifacts.

Out of scope:

- Adding compatibility aliases for retired skill names.
- Treating audit planes as canonical ownership boundaries.
- Replacing OpenSpec lifecycle semantics or command-plane ownership.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-portfolio-contract-governance; reuse=extend;
  change=tracked skills must be governed by a subject-owned activation contract with explicit
  composition, lifecycle, retired-name, and eval-feedback rules;
  facet:surface=skills,docs,schema,cli; facet:lifecycle=authoring,validation,archive;
  facet:authority=repo-local

---

## Impact

- Skill contract and docs:

  - `.config/tooling/repo/skill_activation_contracts.toml`
  - `skills/README.md`
  - `skills/*/SKILL.md`
  - `skills/*/agents/interface.yaml`
  - `skills/*/eval.yaml`

- Tooling and tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/skill_activation/model/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/`
  - `tests/unit/di_effect_tooling/repo/runtime/skill_activation/`
  - `tests/unit/di_effect_tooling/repo/opportunity/`

- Operational risk:

  - Retired skill names fail active-surface checks instead of staying as aliases.
  - Declared composition becomes part of the activation contract, so future overlap must be
    intentional and reviewable.
