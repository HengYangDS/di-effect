# Proposal: Preserve Retried GitLab Job Evidence

---

## Why

Remote CI residuals must enter retained evidence before they can drive skill evolution. The May 27,
2026 `master` pipeline had a `precommit` job fail while `pip install .` was installing a pre-commit
environment:

`Connection broken: IncompleteRead(0 bytes read, 757421 more expected)`

Retrying the job succeeded, and the same SHA had already passed on `dev`, so the root cause was a
remote dependency-stream interruption rather than a repository code failure. However, the default
GitLab pipeline jobs endpoint hides the old failed job after retry. That means the repo-owned
`di-effect ci evidence gitlab-pipelines --include-failed-job-traces` command can miss exactly the
failure row that explains the incident.

---

## What Changes

In scope:

- Fetch GitLab pipeline jobs with `include_retried=true` whenever failed job traces are requested.
- Sort captured job rows by observed lifecycle timestamps and job id before appending evidence, so a
  retried failure is recorded before its successful retry.
- Add focused tests proving the failed row is captured, trace-classified, and closed by the retry
  success row.
- Update the remote CI evidence contract.

Out of scope:

- Mutating remote pipelines from the evidence command.
- Adding a new CI skill, datastore, or parser dependency.
- Changing the normal `--include-jobs` default when failed traces are not requested.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=remote-ci-evidence; reuse=extend; change=GitLab failed-trace
  evidence capture must include retried jobs and append retried failure rows before recovery rows;
  facet:surface=cli; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/evidence/gitlab_pipelines.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_pipeline_evidence.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Operational risks:

  - Evidence captures with failed traces may append more job rows for retried jobs, but only when
    explicitly requested.
  - The command remains read-only against GitLab; retry/cancel remains outside this evidence capture
    path.
