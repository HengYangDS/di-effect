# CI/CD Surfaces

CI templates, emulator configs, and runtime helpers for policy, tests, and portability gates. The
repository keeps hosted templates as source artifacts and defaults to local CI execution through
`di-effect ci pipeline --mode full`; pipeline orchestration lives in
[`control.py`][implementation-control].

---

## Role

- **Role**: Source templates (curated).
- **Consumers**: Tracked generated [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml),
  tracked generated [`.gitlab-ci.yml`](../../.gitlab-ci.yml), local validators, or external CI
  configs.
- Tracked-under-ignored is invalid: hosted CI YAMLs are reviewable repo projections, so they stay
  tracked and must not match [`.gitignore`](../../.gitignore). Ignore rules only cover local
  helper/runtime materialization.

---

## Layout

- [`scripts/`](scripts/): executable CI helpers shared by hosted jobs and local emulators.
- [`templates/hosted/`](templates/hosted/): source templates for tracked hosted CI projections.
- [`templates/project/`](templates/project/): project-level generated-template sources.
- [`emulators/`](emulators/): local Act and gitlab-ci-local configs.
- [`policies/`](policies/): static CI policy data.

---

## Activation

- Generate GitHub workflow: `di-effect ci templates sync --target github --force`
- Generate GitLab pipeline: `di-effect ci templates sync --target gitlab --force`
- Validate template drift: `di-effect ci templates sync --target github,gitlab --check`
- Check GitHub/GitLab template projection consistency:
  `di-effect ci templates sync --target github,gitlab --check`
- Enforce generated file presence while checking:
  `di-effect ci templates sync --target github,gitlab --check --require-present`
- Hosted template sync implementation:
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py`][implementation-templates]
- Local full gate (platform-agnostic): `di-effect ci pipeline --mode full`
- Local fast gate: `di-effect ci pipeline --mode fast`
- Local strict gate:
  `di-effect ci pipeline --mode full --check-hosted-templates --hosted-templates-require-present`
- Public emulator surfaces: `di-effect ci emulation --mode check|github|gitlab|both`,
  `di-effect ci act`, and `di-effect ci gitlab-local`
- Docker gate compose/project defaults are resolved from
  `packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py`
  ([implementation][implementation-defaults]). Do not hand-copy ad hoc
  `docker compose --project-name ... -f tools/...` command strings.
- Local full gate with automatic cross-platform safe fixes:
  `di-effect ci pipeline --mode full --auto-fix-cross-platform`
- Local full gate with automatic cross-platform safe fixes + refactor opportunity scan:
  `di-effect ci pipeline --mode full --auto-fix-cross-platform` `--auto-scan-refactor-opportunities`
- Local full gate with automatic cross-platform safe fixes + scan + task sync:
  `di-effect ci pipeline --mode full --auto-fix-cross-platform`
  `--auto-scan-refactor-opportunities --auto-sync-refactor-tasks`
- Local full gate with cross-platform autofix + refactor+skill scan:
  `di-effect ci pipeline --mode full --auto-fix-cross-platform`
  `--auto-scan-refactor-opportunities --auto-scan-skill-opportunities`
- Local full gate with cross-platform autofix + refactor+skill scan + task sync:
  `di-effect ci pipeline --mode full --auto-fix-cross-platform`
  `--auto-scan-refactor-opportunities --auto-sync-refactor-tasks`
  `--auto-scan-skill-opportunities --auto-sync-skill-tasks`
- Cross-platform check report via
  `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability`
  `cross_platform.py` ([implementation][implementation-cross-platform]):
  `di-effect repo check portability cross-platform --report-path
  var/reports/compliance/cross-platform-portability.json`
- Local full gate with proactive docs opportunity scan:
  `di-effect ci pipeline --mode full --auto-optimize-docs`
- GitHub Actions local emulator (preferred):

  ```bash
  di-effect ci act
  ```

- Local `act` workflows intentionally do not enable `actions/setup-python` dependency caching; the
  GitHub cache service is not part of the local emulator contract, and cache restore/save warnings
  can hide real bootstrap drift.
- `actions/setup-python@v5` can emit a Node runtime `punycode` deprecation warning under local
  `act`. Treat that as external action/runtime noise only after the job succeeds and repo-owned
  bootstrap warnings such as pip root/cache messages, missing artifacts, and interpreter drift are
  absent.
- GitLab local emulator (preferred):

  ```bash
  di-effect ci gitlab-local
  ```

- Hosted GitLab jobs repair copied linked-worktree git metadata only for local emulation. A
  `gitdir:` pointer that cannot be resolved inside the container is converted into a synthetic local
  baseline, and changed-path filters must fail closed instead of turning git failures into skipped
  work.
- Emulator source entrypoints:
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/act.py`][implementation-act]
  and `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/gitlab_local.py`
  ([implementation][implementation-gitlab-local])
- Unified emulator entrypoints (preferred):

  ```bash
  di-effect ci emulation --mode check
  di-effect ci emulation --mode both
  di-effect ci emulation --mode github
  di-effect ci emulation --mode gitlab
  ```

- Local GitHub emulator portability matrix lane (py312-py314):

  ```bash
  di-effect ci emulation --mode github --act-workflow .config/ci/emulators/act.matrix.yml
  ```

- Local GitLab emulator portability matrix lane (py312-py314):

  ```bash
  di-effect ci emulation --mode gitlab --gitlab-pipeline-file .config/ci/emulators/gitlab.matrix.yml
  ```

- Run both local matrix lanes:

  ```bash
  di-effect ci emulation --mode both --act-workflow .config/ci/emulators/act.matrix.yml --gitlab-pipeline-file .config/ci/emulators/gitlab.matrix.yml
  ```

- Host execution for emulator scripts is break-glass only: set `DI_EFFECT_HOOKS='runtime=host'` for
  emergency use.

---

## Hosted CI Drift Closeout

Use this closeout order when a local task fixes hosted CI bootstrap, emulator drift, command-plane
startup, or MCP service evidence. Do not replace these gates with narrower focused tests unless the
first failing gate has already been classified and fixed.

1. Confirm worktree state and primary checkout invariants:

   ```bash
   git status --short
   git -C <primary-checkout> branch --show-current
   git -C <primary-checkout> status --short
   ```

1. Verify changed Markdown formatting before emulator copies hide the local file context:

   ```bash
   di-effect docs format markdown --check <changed-markdown-files>
   ```

1. Verify changed Markdown line-breaks before emulator copies hide the local file context:

   ```bash
   di-effect docs check content markdown-line-breaks --no-cache <changed-markdown-files>
   ```

1. Run the GitLab local fast emulator:

   ```bash
   di-effect ci gitlab-local --pipeline-file .config/ci/emulators/gitlab.yml --job ci_fast
   ```

   CI Python dependency installs must go through the repo-owned
   `.config/ci/scripts/install_python_dependencies.sh` bootstrap helper. The helper retries pip and
   uv dependency installs within a bounded attempt budget, sets a bounded uv HTTP timeout that
   hosted runners can override, uses `--root-user-action=ignore` when supported, and filters only
   the known legacy pip root-user warning line otherwise while preserving pip stderr and exit
   status.

1. Run the GitLab local Python portability matrix when interpreter compatibility or hosted matrix
   drift is in scope:

   ```bash
   di-effect ci gitlab-local --pipeline-file .config/ci/emulators/gitlab.matrix.yml --job python_portability_matrix
   ```

   Scan the matrix logs for warnings as well as failures. Retired epoch or old-container signals
   such as module-level `__getattr__`, `subprocess.run` kwargs, old Git option support, stale
   worktree metadata, and pip root-user warnings should be fixed in shared helpers or classified
   before closeout. If an optional-service import test fails across every matrix interpreter, verify
   that the test patches a repo-owned lazy import boundary instead of a module-level implementation
   detail such as `importlib`.

1. Run the GitHub Actions local fast emulator:

   ```bash
   di-effect ci act --job ci-fast
   ```

   Inspect the step output for warnings as well as failures. Repo-owned warnings from pip, cache
   paths, generated artifacts, command bootstrap, or fallback interpreters must be fixed before
   closeout. External action/runtime deprecations such as `actions/setup-python@v5` `punycode`
   warnings should be recorded as classified noise, not hidden inside a green status.

1. When hosted `docs` failed or docs/tool bootstrap changed, run the hosted GitLab docs job locally:

   ```bash
   di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job docs
   ```

   Inspect `.gitlab-ci-local/output/docs.log` for warnings as well as errors. Missing
   artifacts/cache paths, copied-worktree git repair, fallback scope messages, pip deprecation
   warnings, uv hardlink fallback warnings, and unavailable external tools are drift signals unless
   they are intentionally documented. Debian package post-install messages such as the `xdg-utils`
   `update-alternatives` missing manpage warning are external package noise when the browser-backed
   docs checks and markdownlint pass. Hosted GitLab keeps the pip/uv dependency download cache
   separate from repo-owned policy result caches; dependency cache entries may be written by normal
   jobs after dependency bootstrap, while policy result cache writeback is isolated by GitLab ref
   slug and serialized only inside the same ref's `policy-cache-${CI_COMMIT_REF_SLUG}` resource
   group. Hosted GitLab bootstrap pre-seeds and finalizes declared cache directories with non-hidden
   sentinel files so cleanup-capable jobs do not produce repo-owned `no matching files` warnings
   during cache upload; a first-run cache miss is classified as runner cache state rather than
   source drift. When GitLab logs cache extraction but policy still reports `cache=0/N` after a warm
   run, compare the `Policy cache surface summary (before-policy)` and
   `Policy cache fingerprint summary (before-policy)` lines with the preflight cache diagnostic
   lines before changing policy fingerprints. If the before-policy summary has no entries or the
   stable entry digest changes unexpectedly between runner cache archives, inspect the Runner cache
   backend or `/cache` volume topology first.

1. Verify hosted template projections are in sync:

   ```bash
   di-effect ci templates sync --target github,gitlab --check --require-present
   ```

1. Verify generated DocOS registry state:

   ```bash
   di-effect docs sync registry --check
   ```

1. Verify generated DocOS artifacts:

   ```bash
   di-effect docs artifacts control --check
   ```

1. Verify generated documentation auto blocks:

   ```bash
   di-effect docs auto-blocks --check
   ```

1. Verify Markdown reference-break normalization before hosted docs jobs:

   ```bash
   di-effect docs normalize markdown reference-breaks --check <changed-markdown-files>
   ```

1. Verify Python 3.12 epoch for changed governed paths:

   ```bash
   di-effect repo epoch python312-readiness --output summary
   ```

1. Run changed tests against the working-tree scope:

   ```bash
   di-effect test changed --working-tree-scope --fallback none --fast --no-coverage --no-cov-fail
   ```

1. If an active OpenSpec change now has every task complete, archive it before remote verification:

   ```bash
   di-effect repo openspec official archive <change-slug> --yes
   di-effect repo openspec archive-layout --check
   ```

   Hosted policy treats a completed-but-active OpenSpec change as an error. Do not push `dev` or
   `master` while an active change folder has a synchronized complete task block. OpenSpec
   post-archive pending-workspace advisories are valid only for real worktree, index, or untracked
   lifecycle mutations; a CI changed-scope diff containing archived paths must not be treated as a
   dirty workspace.

If an emulator fails, stop broad reruns and capture the failing command, exit code, first failing
lane, interpreter path evidence such as `python=...`, and the smallest command that reproduces the
failure. GitLab local failures should be triaged from `.gitlab-ci-local/output/<job>.log`; GitHub
`act` failures should be triaged from the step output before rerunning. Fix shared bootstrap or
changed-scope mechanisms instead of patching only the last visible failing test.

If a hosted GitLab pipeline remains `created` while its jobs also remain `created` with
`queued_duration=null`, `runner=null`, no tags, and no resource group, treat that as a scheduler
assignment incident until proven otherwise. First prove repository/job-script validity with the
matching local GitLab emulator job. Then verify runner readiness separately. If a retried diagnostic
or same-SHA pipeline receives runner assignments and succeeds, cancel and retry the stale pipeline
before changing repository code. Retain the concrete observation in
`var/evidence/ci/remote-pipelines.events.jsonl` with stuck age, assignment counts, emulator proof,
retry action, and recovered status.

After a newer hosted GitLab pipeline succeeds, record the provider status through the repo command
plane so stale retained residuals close as structured evidence:

```bash
di-effect ci evidence gitlab-pipelines --project <project-id> --ref dev --ref master
```

Use `--pipeline-id <id>` when the closeout depends on a specific diagnostic pipeline. The command
appends canonical `remote_ci_pipeline_observation` rows; manual JSONL rows should be reserved for
assignment-count, emulator-proof, runner-readiness, and retry-classification facts that the pipeline
endpoint does not expose.

When the root cause is visible only in a failed job trace, capture job-level evidence explicitly:

```bash
di-effect ci evidence gitlab-pipelines --project <project-id> --pipeline-id <id> --include-jobs --include-failed-job-traces
```

This remains read-only against GitLab. The retained row is a compact `remote_ci_job_observation`;
full traces are not stored. Dependency-fetch failures such as pip `IncompleteRead` should be
retained as CI runtime parity evidence with retry posture before deciding whether to patch
repository code or retry the hosted job.

When the retained observation already includes `recovery_action=cancel-and-retry` and
`recovered_status=success`, treat the remote incident as closed for live opportunity projection. The
evidence conclusion is: local emulator success proves repository/job-script validity for the tested
lane, runner readiness proves the registered runner was available to accept work, and the retried
remote pipeline success proves provider scheduler recovery. Do not patch repository code merely to
unstick the original `created` pipeline after those facts are present.

Remote verification requires a publishable branch. Keep `task/*` and `integration/*` local-only;
when remote review is allowed, export through `di-effect repo task-branch export-submit ... --push`
instead of pushing a task branch.

---

## Defaults

- Policy runs in fast mode on push/PR by default; scheduled pipelines use `scheduled` mode (adds
  full doc checks). Override with `DI_EFFECT_POLICY_MODE=fast|full|scheduled` and use
  `DI_EFFECT_POLICY_CHANGED_ONLY=0` to force full mode.
- Policy runs generate `var/reports/compliance/format-compliance.json`; archive it as a CI artifact
  when available.
- Hosted policy jobs finalize `var/reports/compliance` after cleanup-capable gates so failed jobs do
  not emit `no matching files` artifact warnings.
- Hosted policy jobs also retain repo-local MCP smoke logs under `var/tools/mcp/smoke` so remote
  OpenSpec smoke failures do not collapse to trace-only diagnostics.
- Policy runs also generate `var/reports/compliance/cross-platform-portability.json` via
  `check_cross_platform_portability --report-path ...`.
- `run_ci_pipeline --auto-scan-refactor-opportunities` emits ranked opportunity artifacts under
  `var/artifacts/refactor/` and can optionally sync control-plane tasks via
  `--auto-sync-refactor-tasks`.
- `run_ci_pipeline --auto-scan-skill-opportunities` emits ranked opportunity artifacts under
  `var/artifacts/skills/` and can optionally sync control-plane tasks via `--auto-sync-skill-tasks`.
- Policy includes `check_ci_template_consistency`, so GitHub/GitLab templates must keep shared
  policy/pre-commit/docs/test/benchmark command tokens aligned.
- Policy type gates run `mypy` plus supplemental `ty`; repository portability is enforced as
  py312-py314 via matrix lanes plus the Python 3.12 epoch readiness gate.
- `DI_EFFECT_POLICY_DOCS_CHANGED_ONLY=1` scopes markdown/doc checks to changed markdown files.
- Fast Mermaid gate performance cap can be tuned with `DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS`.
  Threshold source priority is: `--max-workflow-seconds` CLI >
  `DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS` > adaptive history > default `6.0`. With cache enabled,
  if this variable is unset, the gate can auto-raise from recent `workflow_seconds` history under
  `var/artifacts/docs/diagram-design/workflow_seconds_history.json`. Adaptive tuning knobs:
  `DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES`, `DI_EFFECT_MERMAID_ADAPTIVE_WINDOW`,
  `DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO`, `DI_EFFECT_MERMAID_ADAPTIVE_MIN_SECONDS`,
  `DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS`, and history retention `DI_EFFECT_MERMAID_HISTORY_LIMIT`.
- CLI smoke caches live under `var/cache/cli_smoke.json` plus related `var/cache/cli_*.json`; cache
  them in CI to speed repeated policy runs.
- GitHub template includes a weekly schedule; remove or adjust as needed.
- GitHub template includes a cross-platform smoke matrix (`ubuntu-latest`, `windows-latest`,
  `macos-latest`) for cross-platform portability + lock-marker + fast-test verification.
- Cross-platform smoke jobs emit OS-specific portability reports under
  `var/reports/compliance/cross-platform-portability-<runner.os>.json` and upload them as artifacts.
- GitHub scheduled runs include `refactor-opportunity-scan` to auto-generate
  `var/artifacts/refactor/opportunities.{json,md}` and
  `var/artifacts/skills/opportunities.{json,md}` plus a fresh
  `var/reports/compliance/cross-platform-portability.json` artifact.
- GitLab scheduled runs include the same `refactor-opportunity-scan` job and artifact contract
  (`var/artifacts/refactor/` + `var/artifacts/skills/` +
  `var/reports/compliance/cross-platform-portability.json`).
- Cross-platform portability guardrails are configured in
  [`.config/ci/policies/cross-platform-portability.toml`][policy-cross-platform-portability].
- Python 3.12 jobs install from `.lock` files for faster, pinned resolution.
- The default hosted test job keeps coverage XML/JUnit artifacts but runs
  `di-effect test run --no-cov-fail`; repository-wide coverage fail-under is not a hosted test-stage
  gate until a dedicated coverage lane owns that threshold.
- Additional jobs validate terminal `optional-pydantic{,-profile}` behavior against the Pydantic 2
  optional runtime family using isolated smoke venvs. Optional dependency lockfiles must not mutate
  the interpreter that runs the `di-effect` command plane.
- Pydantic profiles (orchestration/governance/db/dataeng) are isolated; enable them explicitly in CI
  to avoid dependency conflicts.
- Policy jobs can run changed-only when a base SHA is available; disable with
  `DI_EFFECT_POLICY_CHANGED_ONLY=0` to always run full policy.
- Hosted GitLab keeps `policy`, fast-lane `precommit`, and `gitleaks` always on, but documentation,
  architecture, portability, default tests, and optional pydantic lanes use job-level
  `rules:changes` so unrelated pushes do not pay runner startup, dependency bootstrap, or artifact
  upload cost for those lanes. Schedules, manual/API/triggered runs, and tags run the heavy lanes
  fail-closed.
- GitLab default proof lanes, including the local emulator, use `python:3.12` rather than the slim
  image so checkout bootstrap starts with `git`, `curl`, and CA certificates already available.
  Python 3.12 remains the runtime floor; the 3.13 and 3.14 images are portability lanes only.
- Local CI emulators bind `DI_EFFECT_CI_PYTHON_INDEX_URL` to the same repo-owned package-index input
  used by the Python dependency helper, so local proof does not silently fall back to the default
  PyPI index when the local runner topology needs a mirror.
- Hosted GitLab installs the Chromium-compatible Mermaid browser only when full/scheduled proof,
  unavailable diff, Mermaid runtime changes, or changed Markdown containing Mermaid fences make
  Mermaid rendering possible; unrelated fast diffs and generic CI bootstrap edits skip that browser
  bootstrap. When a shallow checkout is missing the diff base, the browser bootstrap first attempts
  a bounded fetch before it falls back to fail-closed proof. Browser installation prefers the
  smaller headless Chromium shell package before the full Chromium package so hosted Linux/arm64
  runners do not make Mermaid proof depend on a heavyweight desktop browser install.
- Hosted GitLab heavy lanes set `needs: []` so relevant validation can start when the pipeline is
  created instead of waiting for the policy stage. Hosted GitHub mirrors that non-serialized shape
  by avoiding unnecessary `needs: policy` edges and cancelling obsolete runs for the same ref.
- Format-selection gates are always blocking; `local`/`fast` use changed-only scope and
  `full`/`scheduled` use full-repo scope.
- Test jobs honor `DI_EFFECT_TEST_DURATIONS` (slow-test reporting) and `DI_EFFECT_COV_EPSILON`
  (coverage fail-under tolerance).
- Pip-audit defaults are set via `DI_EFFECT_RUN_PIP_AUDIT_TIMEOUT` and
  `DI_EFFECT_RUN_PIP_AUDIT_CACHE_DIR` to stabilize networked audits.
- `di-effect test changed --working-tree-scope` derives exact mirrored tests, structural dependency
  targets, and nearest namespace/package/tool fallback scope directly from repository layout; the
  retired `test-impact-map` config surface no longer participates in changed-test routing.
- LikeC4 Mermaid generation is opt-in via `DI_EFFECT_LIKEC4=1`; outputs land in
  `var/artifacts/likec4`. Use `DI_EFFECT_LIKEC4_CLEAN=0` to keep prior outputs and
  `DI_EFFECT_LIKEC4_REQUIRED=1` to fail when Node/npm is unavailable. GitLab templates resolve Node
  from [`.node-version`](../../.node-version) through the repo-owned binary-cache bootstrap first,
  with NodeSource retained only as a fallback path.
- Hosted and emulator bootstrap downloads use
  [`.config/ci/scripts/download_file.sh`](scripts/download_file.sh) for bounded retries, timeout
  controls, low-speed guards, resumable partial payloads, temp-file staging, and non-empty output
  checks before archive extraction or GPG dearmor. The helper preserves retryable partial downloads
  between attempts, falls back to a fresh transfer when a server rejects range resume, and only
  moves a successful non-empty temporary payload into the destination cache path. Python dependency
  bootstrap is centralized in
  [`.config/ci/scripts/install_python_dependencies.sh`](scripts/install_python_dependencies.sh); it
  derives pip and uv package-index configuration from one CI input and passes uv's default index
  explicitly so a mirror-selected runner does not silently resolve against PyPI. It also exports a
  bounded uv HTTP timeout so slow mirrored wheel downloads retry at the install-helper layer instead
  of failing each uv request at the default short timeout. Release-binary tools such as actionlint,
  taplo, shfmt, and gitleaks install through
  [`.config/ci/scripts/install_ci_binary_tool.sh`](scripts/install_ci_binary_tool.sh), which caches
  downloaded archives under `var/cache/ci-tools`, extracts into `var/tools/ci/tools`, and links
  executables into `var/tools/ci/bin`. Missing system packages are installed through
  [`.config/ci/scripts/install_system_packages.sh`](scripts/install_system_packages.sh), which
  retries supported package managers, stores apt lists and archives under `var/cache/apt`, and
  treats partial apt index updates as retryable failures unless a restored apt list cache is already
  available for package install. Node bootstrap is centralized in
  [`.config/ci/scripts/install_node_from_nodesource.sh`][implementation-node-bootstrap]: it caches
  verified official Node archives under `var/cache/node`, links tools into `var/tools/ci/bin`, and
  invokes system-package installation only for missing prerequisite tools before keeping NodeSource
  apt setup as fallback. ShellCheck bootstrap prefers the official Linux release archive cached
  under `var/cache/shellcheck` and uses apt/apk only as fallback, so pre-commit does not cold-depend
  on Debian apt when the hosted default image already provides the download prerequisites.
- Docs jobs run `di-effect docs check run` via
  [`packages/di-effect-tooling/src/di_effect_tooling/docs/checks/cli/run.py`][implementation-run]
  (linkcheck only on schedules) and
  `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([implementation][implementation-quality]); they require Node/npm for Mermaid rendering.
- Architecture jobs run `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli`
  `architecture_graphs.py` ([implementation][implementation-architecture-graphs]) (changed-only by
  default, full on schedules) and emit artifacts under `var/artifacts/diagrams` and
  `var/reports/architecture`. Changed-only runs can legitimately produce no diagrams, so hosted
  GitLab finalizes both declared artifact roots in `after_script` with visible placeholders before
  artifact/cache upload.
- Scheduled benchmark jobs (GitHub schedule/GitLab schedules) restore a cached baseline from
  `var/benchmarks/.baseline`, compare against new results, and refresh the baseline on success.

---

## Core Commands

These templates rely on repo tooling (see
[`docs/guides/reference/runbook-registry.md`][runbook-runbook-registry]):

- [RUN-01](../../docs/guides/reference/runbook-registry.md#policy--quality-gates) (policy gates)
- [RUN-10](../../docs/guides/reference/runbook-registry.md#tests) (tests)
- [RUN-13](../../docs/guides/reference/runbook-registry.md#tests) (matrix tests)
- [RUN-16](../../docs/guides/reference/runbook-registry.md#docs--publishing) /
  [RUN-17](../../docs/guides/reference/runbook-registry.md#docs--publishing) (docs + linkcheck)
- [RUN-50](../../docs/guides/reference/runbook-registry.md#architecture--analysis) (architecture
  graphs)

---

## Notes

- Matrix jobs (py312-py314) run a fast test pass to enforce Python-version support.
- Local matrix emulator configs ([`emulators/act.matrix.yml`](emulators/act.matrix.yml),
  [`emulators/gitlab.matrix.yml`](emulators/gitlab.matrix.yml)) execute
  `di-effect test run --fast --no-coverage --no-cov-fail` per Python version to align with hosted
  portability matrix behavior.
- Hosted policy lanes and the local GitLab fast emulator run repo-local MCP smoke before policy when
  the changed scope touches MCP-sensitive surfaces, so MCP service evidence is produced before the
  policy gate evaluates it.
- Hosted pydantic test lanes run
  [`scripts/run_optional_pydantic_smoke.sh`](scripts/run_optional_pydantic_smoke.sh), which creates
  a disposable venv, installs repo-local runtime packages plus the selected optional lockfile, runs
  `pip check`, asserts the expected pydantic major version, and executes focused runtime
  compatibility tests. This keeps resolver warnings and dependency conflicts inside the lane that
  owns them instead of breaking the shared command-plane interpreter.
- Optional profile lockfiles must encode the same Python markers as the package metadata. Native
  build fallbacks are owned by the active Python 3.12 optional-dependency SSOT and must be fixed in
  package metadata plus regenerated manifests/locks instead of skipped in the profile lane.
- Optional pydantic smoke treats warnings as failures, disables third-party pytest plugin autoload,
  explicitly loads the repo-required `pytest-timeout` plugin, and clears the entry-point-based
  `required_plugins` check for this isolated smoke. Known third-party governance-profile warnings
  from `openmetadata-ingestion`/ `pkg_resources` and pydantic's `SchemaDiffResult.schema` shadowing
  are narrowly allowlisted at the pytest boundary so new warnings remain visible and fail closed
  without expanding the proof surface through optional plugin import side effects.
- When remote failures land in the hosted test stage, reproduce the exact job through the hosted
  template before pushing another fix, for example:
  `di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job tests` and
  `di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job tests-pydantic`.
- GitLab command-plane bootstrap paths and downloaded helper binaries live under `var/tools/ci/bin`,
  not `var/tmp`. Policy and cleanup gates may prune disposable temp state before later script blocks
  re-enter `di-effect`, while hosted shells can keep resolved command paths for the job lifetime.
- `di-effect ci gitlab-local` refuses non-dry-run execution while untracked files are present
  because gitlab-ci-local container materialization excludes untracked files. Stage or commit new
  files before using the local GitLab emulator as hosted CI proof.
- `di-effect ci gitlab-local` wraps the `rsync` used by gitlab-ci-local so primary checkouts do not
  copy the root `.git/` directory into the Docker materialization tree. This keeps Git fsmonitor
  sockets and worktree metadata out of the copied source while preserving task linked-worktree
  behavior.
- Hosted GitLab local docs jobs consume the governance-facts changed scope frontloaded by
  `di-effect ci gitlab-local` before falling back to in-container git diffs. Synthetic git baselines
  are for copied-worktree repair only; they must not expand a changed-only docs lane into an
  accidental full-repo docs check.
- GitLab CI keeps dependency download cache paths (`var/cache/pip`, `var/cache/uv`,
  `var/cache/node`, `var/cache/shellcheck`, `var/cache/apt`) separate from repo-owned policy result
  cache paths. It bootstraps both cache groups before the first pip invocation, restores cache
  ownership for the current container user, avoids the deprecated pip python-version-warning switch,
  and sets `UV_LINK_MODE=copy` so cache/filesystem topology warnings do not hide real job failures.
- Hosted GitLab policy cache effectiveness depends on deterministic Runner cache storage. A
  local-only Runner cache with fragmented Docker volumes can restore and save cache archives while
  still starving policy preflight of the cache entries written by a different runner slot.
- Hosted policy lanes emit bounded `Policy cache surface summary` and
  `Policy cache fingerprint summary` lines before cached policy preflight and enable preflight cache
  diagnostics. Treat a warm `cache=0/N` with matching before-policy fingerprints as a
  cache-predicate problem; treat empty entries or digest drift as restore or runner-cache storage
  drift.
- Optional docs link probes must stay quiet when their external executable is absent. `lychee`
  absence should emit the explicit skipped-check line, not a required-tool error report, unless a
  lane has intentionally made link checking mandatory.
- Treat emulator warnings as drift signals. Missing artifact/cache paths, copied-worktree git
  failures, and skipped changed-path gates must be fixed or made explicit before closeout.
- Treat duplicate Vale/prose output as local gate-output noise unless the same semantic finding
  appears only in hosted CI. First classify whether the duplicate comes from chunked docs checks,
  strict quality audit aggregation, or the Vale executable itself; do not replace Vale or change
  prose rules until a distinct semantic diagnostic drift is proven.
- Missing hosted artifact-path warnings should be fixed at the job finalization or template layer,
  not by relying on early placeholders that policy cleanup or changed-only skips can remove before
  artifact upload.
- GitLab template assumes Linux container runners; use custom runners when adding Windows/macOS
  jobs.
- Policy jobs include the IDE sync check
  ([SSOT-29](../../docs/guides/reference/runbook-registry.md#ssot-checks-direct)) against the
  [`.config/ide/pycharm` template](../ide/README.md#pycharm).

[implementation-act]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/act.py
[implementation-architecture-graphs]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/architecture_graphs.py
[implementation-control]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py
[implementation-cross-platform]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/cross_platform.py
[implementation-defaults]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py
[implementation-gitlab-local]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/gitlab_local.py
[implementation-node-bootstrap]: scripts/install_node_from_nodesource.sh
[implementation-quality]: ../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[implementation-run]: ../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/cli/run.py
[implementation-templates]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py
[policy-cross-platform-portability]: policies/cross-platform-portability.toml
[runbook-runbook-registry]: ../../docs/guides/reference/runbook-registry.md
