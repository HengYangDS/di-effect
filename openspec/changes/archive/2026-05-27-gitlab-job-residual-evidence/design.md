# Design: GitLab Job Residual Evidence

---

## Intent

Close the gap between remote CI diagnosis and retained evidence by letting the existing GitLab
pipeline evidence command also record job-level facts when explicitly requested.

## Shape

- `--include-jobs` records jobs for each captured pipeline.
- `--include-failed-job-traces` implies job capture and fetches trace text only for failed jobs.
- The command emits one `remote_ci_pipeline_observation` row per captured pipeline and one
  `remote_ci_job_observation` row per captured job.
- Trace-derived details are bounded to compact classification fields:

  - `failure_category`
  - `dependency_source`
  - `failure_pattern`
  - `retry_required`
  - `recovery_action`
  - `log_excerpt`

## Classification

The first pass stays deliberately small:

- pip/PyPI trace with `IncompleteRead`, `ReadTimeoutError`, `Connection broken`, or metadata
  download interruption becomes `failure_category=dependency_fetch`.
- `IncompleteRead` and `ReadTimeoutError` are preserved as the smallest failure pattern.
- The source is `pypi` when the trace names pip, PyPI, package metadata, or `Collecting`.

This keeps the mechanism evidence-first. It does not try to infer application bugs from arbitrary
trace text.

## Boundaries

- The command remains read-only against GitLab.
- The evidence stream remains `var/evidence/ci/remote-pipelines.events.jsonl`.
- Full traces are not persisted.
- Existing scanner routing remains the authority for turning rows into skill opportunities.
