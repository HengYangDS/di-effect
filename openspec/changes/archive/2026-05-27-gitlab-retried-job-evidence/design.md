# Design: Preserve Retried GitLab Job Evidence

---

## Context

`di-effect ci evidence gitlab-pipelines` is the canonical command-plane path for retaining hosted
GitLab pipeline observations. Skill opportunity mining depends on that JSONL stream for remote CI
runtime residuals.

When a failed job is retried, GitLab's default pipeline jobs endpoint returns the latest job view
and omits the older failed attempt. The provider still exposes those attempts through the same
endpoint when `include_retried=true` is requested. The evidence command should use that provider
view only when it needs failed traces, because ordinary status captures do not need the expanded job
set.

The second-order issue is row order. The API returns newer retried jobs before older failed jobs,
but the scanner interprets subsequent rows as newer truth. Evidence capture must append the failed
attempt before the successful retry so closure can be inferred from the retained stream.

---

## Decision

Extend `gitlab_pipeline_jobs_api_endpoint` with an `include_retried` parameter and pass
`include_retried=True` when `include_failed_job_traces` is requested.

Normalize job observations before appending:

- parse the expanded job list into canonical `remote_ci_job_observation` rows;
- sort rows by `created_at`, `started_at`, `finished_at`, and `job_id`;
- fetch traces only for failed rows after sorting;
- append rows in that sorted order.

This keeps the evidence command read-only and keeps residual closure in the existing
`remote_ci_unresolved_runtime_residual_detail_from_rows` scanner logic.

---

## Alternatives

- **Always include retried jobs for `--include-jobs`**: deferred. It increases row volume for
  routine status captures without a trace classification need.
- **Add a separate retry-audit command**: rejected. The existing evidence command already owns
  provider read and local evidence append; a new command would split authority.
- **Let users manually paste failed traces into evidence**: rejected. Manual JSONL editing breaks
  the Chronicle/evidence loop and is exactly what this command should prevent.
