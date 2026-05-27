# Proposal: Remote CI Residual Identity

---

## Why

Remote CI evidence is a first-class input to skill self-discovery. The parser before this change
could clear an unresolved CI runtime residual when any clean remote CI row is unrelated, even when
that row belongs to a different pipeline, ref, SHA, or job. That creates a false negative:
`skill-scan` can miss a live `di-effect-ci-runtime-parity-diagnosis` opportunity because unrelated
success evidence appears in the same append-only JSONL stream.

This batch fixes the evidence semantics, not the storage primitive. JSONL remains the append-only
fact stream; the parser must preserve residual identity before deciding that recovery evidence
closes the live opportunity.

---

## What Changes

In scope:

- Correlate remote CI residual closure by provider plus pipeline/job/run identity or matching
  SHA/ref evidence.
- Preserve existing scheduler residual closure for matching same-ref scheduler recovery evidence.
- Add regression coverage for unrelated clean remote CI observations that must not close a runtime
  residual.
- Add a CI runtime parity proof case so the skill behavior is visible in the proof ledger.
- Update the agent surface contract to make residual identity explicit.

Out of scope:

- Replacing JSONL with a database, index, or alternate parser dependency.
- Changing GitLab/GitHub evidence capture commands.
- Creating or renaming skills.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=remote-ci-residual-identity; reuse=extend; change=remote CI
  evidence mining must close runtime residual opportunities only with matching recovery or matching
  clean observations rather than unrelated rows; facet:lifecycle=runtime; facet:surface=skills;
  facet:consumer=agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/remote_ci.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_remote_ci_evidence.py`
  - `.config/tooling/repo/skill_proofs.toml`
  - `openspec/changes/remote-ci-residual-identity/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Skill opportunity reports can retain a CI runtime residual that was previously cleared by an
    unrelated success row.
  - Existing same-pipeline and same-ref recovery behavior remains covered by focused tests.
