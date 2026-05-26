# Proposal: Skill CI Evidence Closeout

---

## Why

Skill opportunity evidence can retain an old GitLab scheduler residual after subsequent `dev` and
`master` hosted pipelines have already succeeded, because the success facts live in the provider and
chat transcript unless they are written back to the retained remote CI evidence stream.

The lower-entropy fix is not a new skill, datastore, or scanner-side provider lookup. The evidence
axis needs a small command-plane capture step that records provider facts into the existing
`var/evidence/ci/remote-pipelines.events.jsonl` stream. Then the existing scanner rule that closes a
residual on the next clean observation remains the only live-opportunity authority.

---

## What Changes

In scope:

- Add `di-effect ci evidence gitlab-pipelines` to record hosted GitLab pipeline observations through
  `glab api`.
- Append canonical `remote_ci_pipeline_observation` rows to the existing retained CI evidence JSONL.
- Document the command in the CI runtime parity skill and CI closeout guidance.
- Prove that a captured GitLab success row closes a stale scheduler residual through the existing
  skill-opportunity scanner.

Out of scope:

- Cancelling or retrying remote pipelines.
- Adding a new CI evidence store or parser dependency.
- Letting `skill-scan` call GitLab or any other provider API.
- Creating a new CI scheduler or evidence-management skill.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=remote-ci-evidence-closeout; reuse=extend; change=GitLab hosted
  pipeline status can be captured into retained remote CI evidence so stale scheduler residuals
  close through structured facts; facet:surface=skills,cli

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/evidence/gitlab_pipelines.py`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_pipeline_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `skills/di-effect-ci-runtime-parity-diagnosis/SKILL.md`
  - `skills/di-effect-ci-runtime-parity-diagnosis/references/ci_runtime_parity_reference.md`
  - `.config/ci/README.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Requires `glab` authentication and the caller-provided GitLab project id/path.
  - Writes only ignored local evidence under `var/evidence/ci/`.
  - Does not mutate remote CI state.
