# CI/CD Templates

CI templates for policy, tests, and compatibility gates. The repository keeps these as source
artifacts and defaults to local CI execution (`just ci`, or
`python -m scripts.run.run_ci_pipeline --mode full` when task runners are unavailable; source:
[`scripts/run/run_ci_pipeline.py`](../../scripts/run/run_ci_pipeline.py)).

---

## Role

- **Role**: Source templates (curated).
- **Consumers**: Optional generated [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml),
  optional generated [`.gitlab-ci.yml`](../../.gitlab-ci.yml), or external CI configs.

---

## Templates

- [`github-actions.yml.template`](github-actions.yml.template)
- [`gitlab-ci.yml.template`](gitlab-ci.yml.template)
- [`act.local.yml`](act.local.yml)
- [`act.local.matrix.yml`](act.local.matrix.yml)
- [`gitlab-ci.local.yml`](gitlab-ci.local.yml)
- [`gitlab-ci.local.matrix.yml`](gitlab-ci.local.matrix.yml)
- [`justfile-ci.py.template`](justfile-ci.py.template)
- [`renovate.json.template`](renovate.json.template)

---

## Activation

- Generate GitHub workflow: `python -m scripts.sync.sync_ci_templates --target github --force`
- Generate GitLab pipeline: `python -m scripts.sync.sync_ci_templates --target gitlab --force`
- Validate template drift: `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`
- Check GitHub/GitLab template logic consistency:
  `python -m scripts.checks.check_ci_template_consistency`

- Enforce generated file presence while checking:
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present`

- Hosted template sync source:
  [`scripts/sync/sync_ci_templates.py`](../../scripts/sync/sync_ci_templates.py)

- Local full gate (platform-agnostic): `python -m scripts.run.run_ci_pipeline --mode full`
- Task-runner aliases (recommended): `just ci` (`just ci-fast`, `just ci-strict`)
- Docker gate compose/project defaults are resolved by [`justfile`](../../justfile) from
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py);
  prefer `just` commands or `just docker-gate-exec ...` over raw
  `docker compose --project-name ... -f tools/...` command copies.

- Local full gate with automatic cross-platform safe fixes:
  `python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform`

- Local full gate with automatic cross-platform safe fixes + refactor opportunity discovery:
  `python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform`
  `--auto-discover-refactor-opportunities`

- Local full gate with automatic cross-platform safe fixes + discovery + task sync:
  `python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform`
  `--auto-discover-refactor-opportunities --auto-sync-refactor-tasks`

- Local full gate with cross-platform autofix + refactor+skill discovery:
  `python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform`
  `--auto-discover-refactor-opportunities --auto-discover-skill-opportunities`

- Local full gate with cross-platform autofix + refactor+skill discovery + task sync:
  `python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform`
  `--auto-discover-refactor-opportunities --auto-sync-refactor-tasks`
  `--auto-discover-skill-opportunities --auto-sync-skill-tasks`

- Cross-platform check report via
  [`scripts/checks/check_cross_platform_compat.py`](../../scripts/checks/check_cross_platform_compat.py):
  `python -m scripts.checks.check_cross_platform_compat --report-path var/reports/compliance/cross-platform-compat.json`

- Local full gate with proactive docs opportunity scan:
  `python -m scripts.run.run_ci_pipeline --mode full --auto-optimize-docs`

- GitHub Actions local emulator (preferred):

  ```bash
  just act
  ```

- GitLab local emulator (preferred):

  ```bash
  just gitlab-ci-local
  ```

- Emulator source entrypoints:
  [`scripts/run/run_act.py`](../../scripts/run/run_act.py) and
  [`scripts/run/run_gitlab_ci_local.py`](../../scripts/run/run_gitlab_ci_local.py)

- Emulator source entrypoints:
  [`scripts/run/run_act.py`](../../scripts/run/run_act.py) and
  [`scripts/run/run_gitlab_ci_local.py`](../../scripts/run/run_gitlab_ci_local.py)

- Unified emulator entrypoints (preferred):

  ```bash
  just ci-emulators-check
  just ci-emulators
  just ci-emulators-github
  just ci-emulators-gitlab
  ```

- Local GitHub emulator compatibility matrix lane (py36-py313):

  ```bash
  just ci-emulators-github-matrix
  ```

- Local GitLab emulator compatibility matrix lane (py36-py313):

  ```bash
  just ci-emulators-gitlab-matrix
  ```

- Run both local matrix lanes:

  ```bash
  just ci-emulators-matrix
  ```

- Advanced Docker-gate escape hatches without reintroducing compose literals:

  ```bash
  just act-args args="--list"
  just gitlab-ci-local-args args="--list"
  just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_emulators --mode both"
  ```

- Host execution for emulator scripts is break-glass only: set
  `DI_EFFECT_ALLOW_HOST_GATES=1` for emergency use.

---

## Defaults

- Policy runs in fast mode on push/PR by default; scheduled pipelines use `scheduled` mode (adds
  full doc checks). Override with `DI_EFFECT_POLICY_MODE=fast|full|scheduled` and use
  `DI_EFFECT_POLICY_CHANGED_ONLY=0` to force full mode.

- Policy runs generate `var/reports/compliance/format-compliance.json`; archive it as a CI artifact
  when available.

- Policy runs also generate `var/reports/compliance/cross-platform-compat.json` via
  `check_cross_platform_compat --report-path ...`.

- `run_ci_pipeline --auto-discover-refactor-opportunities` emits ranked opportunity artifacts under
  `var/artifacts/refactor/` and can optionally sync control-plane tasks via
  `--auto-sync-refactor-tasks`.

- `run_ci_pipeline --auto-discover-skill-opportunities` emits ranked opportunity artifacts under
  `var/artifacts/skills/` and can optionally sync control-plane tasks via
  `--auto-sync-skill-tasks`.

- Policy includes `check_ci_template_consistency`, so GitHub/GitLab templates must keep shared
  policy/pre-commit/docs/test/benchmark command tokens aligned.

- Policy type gates run `mypy` plus supplemental `ty` (the `ty` tool lane requires Python 3.8+;
  repository compatibility is still enforced as py36-py313 via matrix lanes + py36 policy gate).

- `DI_EFFECT_POLICY_DOCS_CHANGED_ONLY=1` scopes markdown/doc checks to changed markdown files.
- Fast Mermaid gate performance cap can be tuned with `DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS`.
  Threshold source priority is:
  `--max-workflow-seconds` CLI > `DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS` >
  adaptive history > default `6.0`.
  With cache enabled, if this variable is unset, the gate can auto-raise from recent
  `workflow_seconds` history under `var/artifacts/docs/diagram-design/workflow_seconds_history.json`.
  Adaptive tuning knobs: `DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES`,
  `DI_EFFECT_MERMAID_ADAPTIVE_WINDOW`, `DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO`,
  `DI_EFFECT_MERMAID_ADAPTIVE_MIN_SECONDS`, `DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS`, and
  history retention `DI_EFFECT_MERMAID_HISTORY_LIMIT`.

- CLI smoke caches live under `var/cache/cli_smoke.json` plus related `var/cache/cli_*.json`; cache
  them in CI to speed repeated policy runs.

- GitHub template includes a weekly schedule; remove or adjust as needed.
- GitHub template includes a cross-platform smoke matrix (`ubuntu-latest`, `windows-latest`,
  `macos-latest`) for cross-platform compatibility + lock-marker + fast-test verification.

- Cross-platform smoke jobs emit OS-specific compatibility reports under
  `var/reports/compliance/cross-platform-compat-<runner.os>.json` and upload them as artifacts.

- GitHub scheduled runs include `refactor-opportunity-discovery` to auto-generate
  `var/artifacts/refactor/opportunities.{json,md}` and
  `var/artifacts/skills/opportunities.{json,md}` plus a fresh
  `var/reports/compliance/cross-platform-compat.json` artifact.

- GitLab scheduled runs include the same `refactor-opportunity-discovery` job and artifact contract
  (`var/artifacts/refactor/` + `var/artifacts/skills/` +
  `var/reports/compliance/cross-platform-compat.json`).

- Cross-platform compatibility guardrails are configured in
  [`.config/ci/cross-platform-compat.toml`](cross-platform-compat.toml).

- Python 3.12 jobs install from `.lock` files for faster, pinned resolution.
- Additional jobs validate pydantic v1 vs v2 compatibility using optional lockfiles.
- Pydantic2 profiles (orchestration/governance/db/dataeng) are isolated; enable them explicitly in
  CI to avoid dependency conflicts.

- Policy jobs can run changed-only when a base SHA is available; disable with
  `DI_EFFECT_POLICY_CHANGED_ONLY=0` to always run full policy.

- Format-selection gates are always blocking; `local`/`fast` use changed-only scope and
  `full`/`scheduled` use full-repo scope.

- Test jobs honor `DI_EFFECT_TEST_DURATIONS` (slow-test reporting) and `DI_EFFECT_COV_EPSILON`
  (coverage fail-under tolerance).

- Pip-audit defaults are set via `DI_EFFECT_RUN_PIP_AUDIT_TIMEOUT` and
  `DI_EFFECT_RUN_PIP_AUDIT_CACHE_DIR` to stabilize networked audits.

- `run_changed_tests` derives exact mirrored tests first, then applies explicit entries from
  [`.config/ci/test-impact-map.toml`](test-impact-map.toml), and only then uses
  `fallback = true` mappings or package-level safety-net scope; keep explicit mappings aligned with
  real coverage dependencies.

- LikeC4 Mermaid generation is opt-in via `DI_EFFECT_LIKEC4=1`; outputs land in
  `var/artifacts/likec4`. Use `DI_EFFECT_LIKEC4_CLEAN=0` to keep prior outputs and
  `DI_EFFECT_LIKEC4_REQUIRED=1` to fail when Node/npm is unavailable. GitLab templates install Node
  from [`.node-version`](../../.node-version) (NodeSource) to avoid distro-package drift.

- Docs jobs run [`scripts/run/run_doc_checks.py`](../../scripts/run/run_doc_checks.py)
  (linkcheck only on schedules) and
  [`scripts/checks/check_doc_metrics.py`](../../scripts/checks/check_doc_metrics.py); they
  require Node/npm for Mermaid rendering.

- Architecture jobs run
  [`scripts/run/run_architecture_graphs.py`](../../scripts/run/run_architecture_graphs.py)
  (changed-only by default, full on schedules) and emit artifacts under
  `var/artifacts/diagrams` and `var/reports/architecture`.

- Scheduled benchmark jobs (GitHub schedule/GitLab schedules) restore a cached baseline from
  `var/benchmarks/.baseline`, compare against new results, and refresh the baseline on success.

---

## Core Commands

These templates rely on repo tooling (see
[`docs/guides/reference/runbook-registry.md`](../../docs/guides/reference/runbook-registry.md)):

- [RUN-01](../../docs/guides/reference/runbook-registry.md#policy--quality-gates) (policy gates)
- [RUN-10](../../docs/guides/reference/runbook-registry.md#tests) (tests)
- [RUN-13](../../docs/guides/reference/runbook-registry.md#tests) (matrix tests)
- [RUN-16](../../docs/guides/reference/runbook-registry.md#docs--publishing) /
  [RUN-17](../../docs/guides/reference/runbook-registry.md#docs--publishing)
  (docs + linkcheck)

- [RUN-50](../../docs/guides/reference/runbook-registry.md#architecture--analysis)
  (architecture graphs)

---

## Notes

- Matrix jobs (py36-py313) run a fast test pass to enforce compatibility.
- Local matrix emulator templates ([`act.local.matrix.yml`](act.local.matrix.yml), [`gitlab-ci.local.matrix.yml`](gitlab-ci.local.matrix.yml)) execute
  `python -m scripts.run.run_tests --fast --no-coverage --no-cov-fail` per Python version to align
  with hosted compatibility matrix behavior.

- GitLab template assumes Linux container runners; use custom runners when adding Windows/macOS jobs.
- Policy jobs include the IDE sync check
  ([SSOT-29](../../docs/guides/reference/runbook-registry.md#ssot-checks-direct)) against the
  [`.config/ide/pycharm` template](../ide/README.md#pycharm).
