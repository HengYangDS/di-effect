# Proposal: Align Skill Proof Post-Checks

---

## Why

Skill activation contracts already list closeout `post_checks`, and skill proof suites already carry
`closure_validation` cases. Those two machine-readable surfaces can currently drift: a new required
`di-effect` command may be added to `post_checks` without any closure proof validating that command
family. That leaves a manual review burden for exactly the kind of SKILL surface drift the portfolio
gate should detect.

---

## What Changes

In scope:

- Teach skill proof reporting to require every registered `di-effect` command family in a skill's
  activation `post_checks` to appear in that skill's `closure_validation.validation_commands`.
- Surface the same gap through skill opportunity scanning so `skill-scan` and `skill-proof` agree.
- Add focused tests proving the gate catches a missing post-check command and accepts aligned
  closure validation commands.

Out of scope:

- Executing proof commands.
- Requiring prose-only post-check obligations to become commands.
- Changing command-plane registration semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-proof-post-check-alignment; reuse=extend; change=skill
  closure proof suites cover registered activation post-check command families

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/**`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_proof_composition.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No CLI surface change.
  - Existing proof reports may fail if a future activation contract adds a registered post-check
    command without closure proof coverage.
