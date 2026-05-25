# Design: Remote CI Dependency Evidence

---

## Reuse Decision

Decision: `reuse`.

The existing `var/evidence/ci/remote-pipelines.events.jsonl` lane already owns retained remote CI
runtime observations for skill discovery. The change broadens the parser from scheduler residuals to
job-level runtime residuals, while leaving the report issue, `ci_runtime_residual_evidence`, and
owning skill unchanged.

---

## Shape

The parser accepts structured job-level rows such as:

```json
{"event":"remote_ci_job_observation","provider":"gitlab","pipeline_id":2010,"job_id":16136,"job_name":"policy","status":"failed","failure_category":"dependency_fetch","dependency_source":"pypi","failure_pattern":"ReadTimeoutError","retry_required":true,"recovery_action":"job-retry"}
```

and:

```json
{"event":"remote_ci_job_observation","provider":"gitlab","pipeline_id":2010,"job_id":16150,"job_name":"policy","status":"failed","failure_category":"mcp_smoke_timeout","failure_pattern":"openspec call_tool timed out after 60s","retry_required":true,"recovery_action":"increase-smoke-budget"}
```

Residual detection is explicit and bounded:

- scheduler residuals keep the existing `created` and `waiting_for_resource` logic;
- runtime residuals require `status=failed` plus either a residual boolean or an allowed
  `failure_category`;
- clean parseable remote CI rows still close the unresolved opportunity.

The parser remains offline and deterministic. It does not fetch job traces, inspect GitLab APIs, or
interpret arbitrary prose. Hosted CI retention separately keeps `var/tools/mcp/smoke` available so
operators can inspect remote OpenSpec smoke stderr instead of relying on collapsed TaskGroup text.

---

## Alternatives

- Add a new skill for dependency fetch failures: rejected because the subject is hosted/runtime CI
  parity, already owned by `di-effect-ci-runtime-parity-diagnosis`.
- Scrape raw job logs directly: rejected because it would raise noise, bind scanner behavior to
  provider log formatting, and duplicate diagnosis work already captured by structured evidence.
- Treat failures as generic quality-gate triage: rejected when local gates pass and the failing fact
  is remote dependency source, runner resource pressure, cache, or provider runtime behavior.
- Drop the OpenSpec MCP smoke tool call back to bridge-status only: rejected because the existing
  repo contract intentionally proves the real OpenSpec tool surface; the smaller fix is timeout
  budget, service scoping, and retained diagnostics.
