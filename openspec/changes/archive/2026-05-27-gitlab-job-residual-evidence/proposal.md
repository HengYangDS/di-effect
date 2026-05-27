# Proposal: GitLab Job Residual Evidence

---

## Why

Remote CI root-cause work needs retained facts at the level where the failure happened. A pipeline
status alone can prove that a hosted run failed or recovered, but it cannot preserve a concrete
job-runtime cause such as a pip dependency download `IncompleteRead` without relying on chat memory
or manual JSONL editing.

The repository already has a CI runtime parity skill and scanner support for structured
`remote_ci_job_observation` rows. The missing part is the capture command: it records GitLab
pipeline observations, but it does not materialize failed job and trace-derived dependency residual
facts.

---

## What Changes

- Extend `di-effect ci evidence gitlab-pipelines` with opt-in GitLab job observation capture.
- Add opt-in failed-job trace inspection for bounded dependency-fetch classification.
- Emit canonical `remote_ci_job_observation` rows into the existing retained CI evidence stream.
- Keep pipeline capture read-only; no cancel, retry, create, or remote mutation is added.

---

## Non-Goals

- No new skill.
- No new evidence store.
- No new dependency or parser.
- No automatic remote retry.
- No broad trace ingestion or full log retention.

---

## Reuse

`extend`: reuse the existing GitLab evidence command, existing CI evidence JSONL stream, existing
remote-CI skill opportunity parser, and existing `di-effect-ci-runtime-parity-diagnosis` owner.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=remote-ci-evidence-capture; reuse=extend; change=record failed
  GitLab job residual facts from bounded traces; invariant=remote CI runtime residuals route to the
  existing CI runtime parity owner; reason=pipeline-level evidence cannot preserve concrete
  dependency-fetch causes; facet:surface=skills; facet:lifecycle=validation

---

## Impact

- Affected paths:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/evidence/gitlab_pipelines.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_pipeline_evidence.py`
  - `skills/di-effect-ci-runtime-parity-diagnosis/references/ci_runtime_parity_reference.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Operational risk:

  - Low. New job and trace capture is opt-in and read-only. Trace evidence is compacted before
    persistence.
