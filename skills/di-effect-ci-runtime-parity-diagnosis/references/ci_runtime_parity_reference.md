# CI Runtime Parity Reference

---

## Contents

- [Closeout Gate Order](#closeout-gate-order)
- [Hardening Loop](#hardening-loop)
- [Failure Record](#failure-record)
- [Retained Remote CI Evidence](#retained-remote-ci-evidence)
- [Root-Cause Patterns](#root-cause-patterns)
- [Mechanism Lessons](#mechanism-lessons)

---

## Closeout Gate Order

Run these gates in this order for remote hosted CI, bootstrap, or emulator parity fixes:

```bash
di-effect docs format markdown --check <changed-markdown-files>
di-effect docs check content markdown-line-breaks --no-cache <changed-markdown-files>
di-effect ci gitlab-local --pipeline-file .config/ci/emulators/gitlab.yml --job ci_fast
di-effect ci gitlab-local --pipeline-file .config/ci/emulators/gitlab.matrix.yml --job python_portability_matrix
di-effect ci act --job ci-fast
di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job python-portability
di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job tests
di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job tests-pydantic
di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job docs
di-effect ci templates sync --target github,gitlab --check --require-present
di-effect docs sync registry --check
di-effect docs artifacts control --check
di-effect docs auto-blocks --check
di-effect docs normalize markdown reference-breaks --check <changed-markdown-files>
di-effect repo epoch python312-readiness --output summary
di-effect test changed --working-tree-scope --fallback none --fast --no-coverage --no-cov-fail
```

Run focused tests only after the first failing gate has been classified and the shared mechanism has
been patched.

Use the changed Markdown paths for `<changed-markdown-files>`. If this check reports paths, run
`di-effect docs format markdown` or `di-effect docs normalize markdown line-breaks` on the reported
paths before rerunning emulators.

## Hardening Loop

Use this loop before, during, and after every CI runtime parity repair:

| Phase         | Required action                                                                                               |
| ------------- | ------------------------------------------------------------------------------------------------------------- |
| Pre-flight    | Confirm primary worktree branch/cleanliness, task branch role, push boundary, and active OpenSpec scope       |
| Pre-flight    | For remote CI failures, capture provider run/pipeline id, job, SHA/ref, first log excerpt, and artifact state |
| Pre-flight    | Generate or sync local MCP client configs before the evidence gate, then prove repo-local MCP venv use        |
| Pre-flight    | Stage new canonical files before emulator runs so copied workspaces expose missing tracked material           |
| In-flight     | Classify the first failing lane and warning before rerunning broad gates                                      |
| In-flight     | Record interpreter evidence, copied-workspace behavior, and generated-artifact drift as mechanism data        |
| In-flight     | Fix shared bootstrap, portability, command-plane, or cache ownership paths instead of a single symptom        |
| Post-closeout | Run the emulator pair, portability matrix when interpreter drift is in scope, policy fast, and changed tests  |
| Post-closeout | Archive any active OpenSpec change whose tasks are all complete before remote verification                    |
| Post-closeout | Verify no task/integration branch is published, retire landed worktrees, and align dev/master locally         |
| Post-closeout | Push only allowed public branches, then inspect remote CI and classify remote-only warnings separately        |

## Failure Record

Capture these fields before changing strategy:

- Command and exit code, or remote provider run/pipeline id when the first signal is remote.
- First failing remote job, emulator step, or policy/test node.
- Interpreter path evidence, especially `python=...` from command-plane or MCP smoke output.
- Whether the workspace is a copied checkout, synthetic git baseline, or primary/task worktree.
- For GitLab local: the relevant `.gitlab-ci-local/output/<job>.log` excerpts.
- For GitHub `act`: the failing step output and the exact `act` workflow/job.
- For remote GitHub Actions: workflow run URL/id, job name, commit SHA/ref, first failing step, and
  artifact or cache warning.
- For remote GitLab CI: pipeline URL/id, job name, commit SHA/ref, first failing log section, and
  artifact or cache warning.
- For remote scheduler residuals: provider, run or pipeline id, ref, SHA, status, stuck age when
  known, job assignment posture (`created_job_count`, `null_runner_job_count`, and
  `null_queued_duration_job_count` when available), runner readiness posture, whether local emulator
  proof passed for the same job script, whether manual retry or retry was required, recovery action,
  and recovered status.
- For remote dependency residuals: provider, pipeline id, job id/name, ref, SHA, dependency source,
  failure category, compact failure pattern, retry action, and recovered status.
- For hosted MCP smoke residuals: provider, pipeline id, job id/name, ref, SHA, failed server, smoke
  phase, timeout budget, retained `var/tools/mcp/smoke` artifact state, retry action, and recovered
  status.
- Warnings that mention missing artifacts, missing caches, failed `git` commands, skipped gates, or
  fallback interpreters. Classify these before treating a green emulator as proof.
- Warnings from external action runtimes or Debian package maintainer scripts. Record them as
  classified noise only after repo-owned bootstrap and proof-lane warnings are absent.
- Next smallest rerun command and why it proves the mechanism.

## Retained Remote CI Evidence

When a hosted pipeline stalls in a provider scheduler state such as GitLab `created`, or when manual
retry is required to move a remote pipeline forward, retain a compact JSONL observation under:

```text
var/evidence/ci/remote-pipelines.events.jsonl
```

Prefer the repo-owned capture command for GitLab pipeline status observations:

```bash
di-effect ci evidence gitlab-pipelines --project <project-id> --ref dev --ref master
```

Use `--pipeline-id <id>` for an exact pipeline. The command reads provider status through `glab api`
and appends canonical `remote_ci_pipeline_observation` rows to the retained evidence stream. This is
the default way to close stale retained residuals after a newer hosted pipeline succeeds; manual
JSONL rows are reserved for facts that the provider pipeline endpoint does not expose, such as
assignment counts, emulator proof, runner readiness, and retry classification.

When one invocation captures multiple refs, the command appends all collected pipeline blocks by
provider creation time across the invocation. Each block keeps the pipeline observation before its
job observations, so retained file order remains compatible with residual closure semantics.

When the root cause sits inside a failed hosted job, add job capture:

```bash
di-effect ci evidence gitlab-pipelines --project <project-id> --pipeline-id <id> --include-jobs --include-failed-job-traces
```

Use trace capture only for diagnosis and closeout evidence. It remains read-only and persists a
compact `remote_ci_job_observation` row rather than the full trace. Dependency-fetch patterns such
as pip `IncompleteRead` are recorded with `failure_category=dependency_fetch`,
`dependency_source=pypi`, `failure_pattern`, `retry_required=true`, and `recovery_action=job-retry`.

Use one observation per line. Include only concrete provider facts:

```json
{"event":"remote_ci_pipeline_observation","provider":"gitlab","pipeline_id":1997,"ref":"master","sha":"a764c4ec","status":"success","manual_retry_required":true,"recovery_action":"retry","recovered_status":"success"}
```

For stale GitLab `created` incidents, include the assignment facts that distinguish provider
scheduler state from repository code or runner execution failures:

```json
{"event":"remote_ci_pipeline_observation","provider":"gitlab","pipeline_id":2013,"ref":"dev","sha":"e6efd8a593bb","status":"created","age_seconds":930,"job_assignment_stalled":true,"job_assignment_residual":true,"runner_assignment_missing":true,"job_count":9,"created_job_count":9,"null_runner_job_count":9,"null_queued_duration_job_count":9,"tag_count":0,"tags_missing":true,"resource_group_missing":true,"runner_online":true,"runner_idle":true,"emulator_proof":"gitlab-local-policy","emulator_status":"success","recovery_action":"cancel-and-retry","recovered_status":"success"}
```

If the same stale-created observation records a concrete recovery action plus
`recovered_status=success`, treat it as closed incident evidence rather than a live opportunity. The
retained fact still supports root-cause reporting: local emulator success rules out repository and
job-script invalidity for the tested lane, runner readiness rules out an unavailable registered
runner, and retried remote runner assignment plus success proves scheduler recovery. If recovery is
not yet recorded, the smallest recovery path is cancel-and-retry for the stale pipeline after local
emulator proof and runner readiness are captured.

When a hosted job fails in provider runtime setup because external dependency sources time out, emit
a job-level row with the smallest concrete pattern:

```json
{"event":"remote_ci_job_observation","provider":"gitlab","pipeline_id":2010,"job_id":16136,"job_name":"policy","ref":"dev","sha":"b87e9ebbc","status":"failed","failure_category":"dependency_fetch","dependency_source":"pypi","failure_pattern":"ReadTimeoutError","retry_required":true,"recovery_action":"job-retry"}
```

When a hosted policy job reaches the runner but fails in repo-local MCP smoke, retain the same
job-level shape instead of treating it as a scheduler residual:

```json
{"event":"remote_ci_job_observation","provider":"gitlab","pipeline_id":2010,"job_id":16150,"job_name":"policy","ref":"dev","sha":"b87e9ebbc","status":"failed","failure_category":"mcp_smoke_timeout","failure_pattern":"openspec call_tool timed out after 60s","retry_required":true,"recovery_action":"increase-smoke-budget"}
```

`di-effect repo opportunity skill-scan` processes parseable remote CI observations in file order.
Rows with `scheduler_residual`, `manual_retry_required`, `retry_required`, or a stuck
`created`/`waiting_for_resource` status route to `di-effect-ci-runtime-parity-diagnosis`. Rows with
`runtime_residual`, `dependency_residual`, `dependency_fetch_residual`,
`external_dependency_residual`, `network_residual`, or `failure_category` values such as
`dependency_fetch`, `package_install`, `network_timeout`, `pypi_timeout`, `apt_fetch`,
`mcp_smoke_timeout`, or `runner_resource_pressure` route to the same owner when the row status is
`failed`. A subsequent matching clean or successfully recovered observation in file order closes the
live opportunity; unrelated clean observations remain retained facts but do not close a distinct
runtime residual.

For stuck `created` or `waiting_for_resource` statuses, prefer concrete timing facts over prose:
include `age_seconds`/`stuck_seconds`, or include the provider `created_at` timestamp plus an
`observed_at`, `checked_at`, or `detected_at` timestamp at least 300 seconds after creation so the
scanner can derive the stuck age. `created` plus null runner facts is not enough by itself in the
first seconds after pipeline creation; pair those facts with age or explicit residual booleans such
as `job_assignment_stalled=true`.

## Root-Cause Patterns

Prefer mechanism fixes for these patterns:

| Symptom                                                                      | Mechanism to inspect                                                                                               |
| ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| Empty changed scope in emulator                                              | Host governance facts transport and copied workspace baseline                                                      |
| MCP dependency missing in hosted Python                                      | MCP smoke client re-exec and repo-local MCP venv selection                                                         |
| MCP smoke `deadline exceeded` after venv re-exec                             | Outer smoke deadline must include init, list-tools, and tool-call time                                             |
| Hosted OpenSpec MCP smoke fails after exactly the tool timeout budget        | Increase the OpenSpec tool-call budget, retain `var/tools/mcp/smoke`, and emit phase-specific timeout diagnostics  |
| Startup `sitecustomize` noise during pip or venv bootstrap                   | Optional startup hook imports and dependency timing                                                                |
| Hosted gitleaks says no hook exists in stage `manual`                        | Align full pre-commit config selection, templates, and local CLI stage                                             |
| Hosted policy passes, then `var/tmp/ci/bin/di-effect` is missing             | Keep CI command-plane bootstrap and helper binaries under stable `var/tools/ci/bin`                                |
| Test fails only in `act` checkout                                            | Thin git history, `HEAD~1` assumptions, or host-specific optional deps                                             |
| Generated docs/policy drift late in CI                                       | Command-plane sync/check for generated artifacts                                                                   |
| Hosted docs reports auto blocks out of date                                  | Run `di-effect docs auto-blocks` and keep `--check` in local closeout                                              |
| Hosted docs reports reference-break normalization                            | Run `di-effect docs normalize markdown reference-breaks` before closeout                                           |
| Hosted docs cannot find `markdownlint-cli2`                                  | Use tracked `npx` fallback and run the hosted docs job locally before closeout                                     |
| GitLab local rsync reports `mkstempsock` in primary checkout                 | Exclude root `.git/` from gitlab-ci-local materialization; fsmonitor sockets are not CI                            |
| GitLab local logs `fatal: not a git repository` in a task tree               | Repair copied linked-worktree git metadata and fail closed on changed-path filters                                 |
| GitLab local warns about a missing cache/artifact path                       | Align declared cache/artifact paths with non-hidden sentinel files in bootstrap/finalizer                          |
| Hosted GitLab warns `no matching files` for policy artifacts                 | Finalize artifact roots after cleanup-capable policy gates, then upload/fail closed                                |
| Hosted architecture warns `var/artifacts/diagrams` is missing                | Changed-only graphs may skip outputs; finalize declared artifact roots in `after_script`                           |
| Hosted policy fails on a completed active OpenSpec change                    | Archive the change through official OpenSpec semantics before remote verification                                  |
| Hosted policy warns that OpenSpec archive paths are pending                  | Pending lifecycle means real worktree/index state, not a bound CI changed-scope manifest                           |
| Hosted GitLab extracts cache but policy stays at `cache=0/N` after warm runs | Compare before-policy cache summary with preflight diagnostics; empty entries indicate Runner cache topology drift |
| GitLab pipeline remains `created` with `queued_duration=null` and no runner  | Prove job scripts with local GitLab emulator, then cancel and retry the stale remote pipeline before changing code |
| GitLab local docs sees the whole repo as changed                             | Consume frontloaded governance-facts scope before synthetic baseline git fallback                                  |
| pip/uv emits cache, deprecation, or hardlink warnings                        | Initialize and re-own caches before pip, avoid deprecated flags, set `UV_LINK_MODE`                                |
| Optional lychee checks emit a required-tool error                            | Use quiet optional executable probes and an explicit skipped-check fallback                                        |
| Hosted tests pass, then coverage fail-under fails the job                    | Keep coverage artifacts but disable fail-under unless a dedicated coverage lane owns it                            |
| Optional pydantic lane breaks `di-effect` after lock install                 | Run optional locks in an isolated smoke venv; do not mutate the command-plane interpreter                          |
| Optional lock install emits resolver conflict warnings                       | Add `pip check` inside the isolated lane and fix/own conflicts there before remote push                            |
| Optional profile falls back to native source build in py312 CI               | Align the package optional-dependency Python marker, generated manifest, and lockfile                              |
| Optional profile emits a third-party runtime warning                         | Run smoke tests with warnings-as-errors and narrowly allowlist only classified warnings                            |
| Hosted portability matrix fails across all Python lanes                      | Treat it as shared bootstrap/planning drift before patching per-version symptoms                                   |
| Retired interpreter startup reports typing-extension errors                  | Confirm the lane was intentionally retired before patching active runtime code                                     |
| Retired interpreter startup reports generic-runtime errors                   | Confirm the lane was intentionally retired before adding compatibility constraints                                 |
| A dev tool such as `pre-commit` cannot resolve                               | Align requirement markers and dev-toolchain checks with the active interpreter                                     |
| Python planning tests require missing Node or `npx`                          | Keep command construction pure and defer executable absence to execution lanes                                     |
| xdist source scans race under `var/reports/tests/pytest-temp`                | Exclude runtime residue such as `var/` from source-boundary scans                                                  |
| GitHub act emits `actions/setup-python` `punycode` deprecation               | Classify as external action/runtime noise after repo-owned bootstrap warnings clear                                |
| Docs job emits `xdg-utils` missing manpage warning                           | Classify as external Debian post-install noise when browser-backed docs checks pass                                |
| Retired interpreter gate catches new test syntax                             | Use typing-compatible annotations in governed paths                                                                |
| Import-time consumers miss lazy policy constants                             | Prebind policy attributes through the shared helper instead of relying on module fallback                          |
| Optional service import test fails across all Python lanes                   | Patch the repo-owned lazy import boundary instead of module-level implementation details                           |
| Retired interpreter `subprocess.run` rejects `stdin=None` with `input`       | Omit `stdin` when command kwargs already pass `input`                                                              |
| Old Git rejects `git apply --allow-empty`                                    | Detect the option failure and retry the shared handoff apply without that flag                                     |
| Missing worktree path is not marked `prunable`                               | Treat absent paths as prunable/ref-only before closeout audit runs git in them                                     |
| Retired interpreter pip emits root-user warnings despite env vars            | Use the CI pip wrapper; preserve exit status and filter only the known warning line                                |

## Mechanism Lessons

- Interpreter drift is evidence about the bootstrap boundary. First check Python language features,
  stdlib behavior, import-time attribute availability, and tool marker compatibility before changing
  product logic.
- Tool option drift belongs in shared helpers. If an older container Git or pip rejects a modern
  option, normalize the option set once and cover it with unit tests.
- Optional dependency tests should verify the public lazy-load behavior. Avoid monkeypatching
  incidental module imports when a small repo-owned import helper can represent the boundary.
- Warning handling must preserve signal. Filter only a known benign warning after recording why it
  is benign; emit all other stderr and keep the original command exit code.
- Optional dependency lockfiles are not command-plane environments. Install them into disposable
  smoke venvs, run `pip check`, assert the selected runtime version, and execute focused tests that
  prove the optional boundary.
- Optional dependency profile markers are part of the proof contract. If a profile is documented as
  unsupported on Python 3.12, the package optional-dependency metadata, generated manifest,
  lockfile, and hosted smoke lane must all encode that boundary so the emulator fails before a
  remote source build or toolchain requirement appears.
- Optional profile warnings are not ignored. Smoke pytest disables third-party plugin autoload,
  explicitly loads repo-required pytest plugins, clears entry-point-based `required_plugins` checks,
  runs with warnings-as-errors, and only narrowly allowlists classified third-party warnings; any
  new warning inside the owned smoke proof should fail the emulator before remote CI.
- Disposable smoke venvs still need repo runtime packages installed as packages. Plain `PYTHONPATH`
  source import can miss package dependencies and turns optional-lane proof into import-path luck.
- CI cache paths need non-hidden sentinel files at both bootstrap and finalization time. Hidden-only
  keep files can still be treated as an empty match set by hosted cache upload, and cleanup-capable
  jobs can remove early sentinels before GitLab archives caches. Warning-free bootstrap should write
  a visible sentinel under each declared cache directory, and `after_script` should re-seed those
  directories immediately before cache upload.
- Hosted GitLab policy cache hits require deterministic runner storage as well as repository-stable
  fingerprints. If GitLab Runner logs a local cache restore without a shared backend, multiple
  Docker cache volumes can make each runner slot observe a different warm state; use a shared cache
  backend or shared `/cache` mount and keep the policy job as the serialized cache writer.
- Hosted policy cache diagnosis has two evidence layers. Cache-surface evidence combines the
  `Policy cache surface summary (before-policy)` line, which proves whether repo-owned cache JSON
  entries exist before policy preflight, with the `Policy cache fingerprint summary (before-policy)`
  line, which proves whether the canonical agent-directives cache fingerprint matches current repo
  inputs. Preflight cache diagnostic lines then classify misses as disabled controls, stale/missing
  entries, or steps without a declared preflight policy.
- A full-suite test pass plus a coverage fail is a gate-design failure, not a product regression.
  Keep the report artifact if useful, but put fail-under enforcement in the lane that explicitly
  owns coverage policy.
- Closeout cleanup must tolerate stale metadata. Missing worktree paths are repository state to
  classify, not directories where audit code should run git commands.
- A completed active OpenSpec change is not closed work. Archive it with official OpenSpec semantics
  before publishing `dev`/`master`, because hosted policy intentionally fails when tasks are
  complete but the lifecycle remains active.
- OpenSpec pending-lifecycle warnings are workspace-state diagnostics. A CI/pre-push changed-scope
  manifest can legitimately contain archived OpenSpec paths from the committed diff; that must not
  be reported as a dirty post-archive workspace.
- Artifact and cache placeholders created at job start are not enough when policy cleanup can prune
  disposable paths or a changed-only proof lane legitimately skips optional output generation.
  Hosted templates must finalize required artifact/cache directories after gates and before GitLab
  artifact/cache upload, with missing compliance artifacts treated as a hard failure where
  supported.
- Primary and linked worktrees expose different Git metadata shapes. Local emulators must normalize
  source materialization at the command boundary, so a primary `.git/` directory with fsmonitor
  sockets cannot fail after the same job already passed from a linked task worktree.

Remote verification is separate from local emulator proof. It requires an allowed submit branch
push; do not publish task or integration branches.
