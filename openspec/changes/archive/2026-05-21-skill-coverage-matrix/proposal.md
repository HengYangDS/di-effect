# Proposal: Skill Coverage Matrix

---

## Why

The skill activation contract is the repository SSOT for tracked skill ownership and path scope, but
`skill-scan` did not expose the full portfolio coverage posture in one compact report section. That
made MECE review possible only by reading `.config/tooling/repo/skill_activation_contracts.toml`
directly and mentally joining it with proof and reference state.

The system needs a simple read-only projection: one matrix that shows subject owners, required
repository scope coverage, proof posture, and reference posture without creating another registry.

---

## What Changes

In scope:

- Add a `coverage_matrix` section to `di-effect repo opportunity skill-scan` JSON output.
- Render `Coverage Matrix` and `Required Scope` sections in the Markdown report.
- Derive all skill ownership and required-scope rows from
  `.config/tooling/repo/skill_activation_contracts.toml`.
- Include proof-suite and references counts as projected posture signals, not as routing authority.
- Document that skill evolution uses the matrix as a projection of activation-contract authority.

Out of scope:

- Creating a second coverage registry or skill inventory.
- Changing activation matching rules, subject ownership rules, or proof-suite semantics.
- Making recommendations that are not backed by tracked activation-contract state.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-coverage-matrix; reuse=extend; change=`skill-scan` MUST
  expose a read-only coverage matrix derived from tracked skill activation contracts so subject
  ownership and required repository scope coverage are inspectable without a parallel routing
  registry; facet:surface=skills,cli,docs; facet:lifecycle=validation; facet:authority=repo-local

---

## Impact

- Affected code and tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_coverage_matrix.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_command.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_coverage_matrix.py`

- Affected skill guidance:

  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`

- Operational risk:

  - `skill-scan` JSON and Markdown artifacts gain new report fields and sections.
  - Existing activation-contract validation remains the blocking authority for contract drift.
