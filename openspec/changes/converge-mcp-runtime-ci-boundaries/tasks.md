# Tasks: Converge MCP Runtime Boundaries In CI

---

## Status

- State: in-progress
- Progress: 32/33 completed
- Last Updated: 2026-04-01

---

## Change Preparation

- [x] 0.1 Confirm the failure is limited to CI base tooling and same-assembly dependency routing.
- [x] 0.2 Route the change to `layer-direction` and `proof-lane-execution` instead of inventing a
  new capability.
- [x] 0.3 Add delta specs for module-scope wrapper ownership and slim-image proof-lane bootstrap.

---

## Implementation

- [x] 1.1 Bootstrap Linux CI base tools required by `gitleaks` and policy jobs.
- [x] 1.2 Move MCP client path defaults into a governed config helper.
- [x] 1.3 Route MCP CLI repo and provider helper access through `mcp.runtime` wrappers.
- [x] 1.4 Add a governed repo worktree catalog helper and align module dependency contracts.
- [x] 1.5 Bootstrap direct pipeline-spec script imports before runtime module loading and install
  `pre-commit` explicitly in CI lanes that invoke `python -m pre_commit`.
- [x] 1.6 Scope hosted pre-commit and raw gitleaks proof lanes to the resolved CI diff, prewarm
  governed MCP evidence for OpenSpec-sensitive, `mcp-core`, and YouTrack-sensitive policy diffs
  through a repo-bootstrapped smoke wrapper that syncs repo-local MCP config with an ensured MCP
  venv before hosted smoke execution, selects the governed service set implied by the resolved
  diff, and relies on runner-provided provider env for remote YouTrack smoke, seed hosted policy
  artifact directories with placeholders, keep the hosted 3.12 dev lock bootstrap selected when
  runner images export patch-level `PYTHON_VERSION` values, harden hosted gitleaks binary bootstrap
  against truncated archive downloads, and align the shared CI consistency token policy with the
  new hosted-lane contract.
- [x] 1.7 Restore Python 3.6-3.9 compat-lane bootstrap by making generated requirements,
  low-version runtime helpers, and governance/MCP smoke tests safe on the declared support floor.
- [x] 1.8 Restore compatibility exports and explicit backend import failures that the compat suite
  still validates on run-policy, MCP client, logging, map-backend helper surfaces, persistent
  collection/context helper imports on Python 3.6-3.8, typing-extension-backed low-floor typing
  symbols, and scoped pre-commit utilities that defer optional imports on compat lanes.
- [x] 1.9 Clear policy follow-on regressions triggered by those restored compat surfaces so static
  analysis, package metadata layout, public-import contracts, and generated CLI artifacts stay
  green in hosted policy runs.
- [x] 1.10 Keep governed repo-pythonpath helper docstrings aligned with hosted policy lint gates so
  formatting-only follow-on commits do not re-break the changed-only policy lane, and surface
  structured MCP smoke failures instead of raw task-group noise when hosted runtime probes fail,
  preserve probe-specific timeout budgets when an MCP tool declares a longer runtime than the
  default smoke step timeout, and allow trusted local HTTP YouTrack MCP hostnames such as
  `host.docker.internal` by rendering the bridge with `mcp-remote --allow-http`, keep hosted
  changed-only policy artifact generation steps ordered ahead of their dependent handoff contract
  validation in clean CI worktrees, and record approved raw-gitleaks false-positive fingerprints
  for governed policy-registry key identifiers that are not secrets, keep newline-controlled
  report/handoff writers on version-compatible file IO helpers for Python 3.7-3.9 proof lanes, and
  harden CI-sensitive unit tests so hosted environment variables and repo-local pytest temp roots do
  not create false regressions unrelated to the runtime boundary change, while keeping handoff
  markdown rendering on explicitly normalized string lists so hosted `ty` policy lanes stay green.
- [x] 1.11 Close the remaining hosted proof-lane regressions by removing Python 3.6
  `contextvars.ContextVar[...]` runtime annotations from governed stdlib surfaces, forcing cached
  `importlib_metadata` fallbacks through explicit imports, widening CLI mock namespace assertions to
  Python 3.7 call semantics, aligning structured check-failure tests with their emitted metadata,
  updating doc/OpenSpec check expectations to the current fast-lane runtime plan, and re-exporting
  the YouTrack admin recovery line-emission hook for runtime-manager tests.
- [x] 1.12 Clear the hosted Linux `ty` follow-on regressions by removing the now-redundant
  `ScopedContextVar` constructor cast, normalizing YouTrack admin recovery mapping coercion to an
  explicit `Dict[str, object]`, and replaying the changed-only policy gate before re-running GitLab
  CI.
- [x] 1.13 Clear the next hosted compat-lane follow-ons by replacing Python 3.6-incompatible
  `re.Match` runtime annotations in OpenSpec task-status helpers, widening git-command mock
  assertions to tuple-style call access for Python 3.7 proof lanes, and making Mermaid render
  failure tests patch command selection so hosted compat jobs do not depend on `npx` being present.
- [x] 1.14 Restore Python 3.6 access to opportunity-default compatibility constants by exporting
  legacy history/markdown/weights aliases as real module globals instead of relying only on
  module-level `__getattr__`, which is unavailable on the declared support floor.
- [x] 1.15 Keep hosted compat-lane YouTrack env fallback deterministic by deriving explicit
  env-file `DI_EFFECT_YOUTRACK_*` fallback values only from `YOUTRACK_MCP_*` source keys instead
  of runner-exported target vars, and load shared script-test support helpers through
  file-location imports so Python 3.6 importlib collection does not depend on namespace-package
  resolution.
- [x] 1.16 Clear the next low-floor compat regressions by routing async tests through compatibility
  loop helpers instead of direct `asyncio.get_running_loop()` / `asyncio.run()`, keeping manual ISO
  parsing and Docker Python cache writes on helpers that remain callable across Python 3.6-3.9, and
  widening AST string-literal extraction in action-profile and inline-script scanners so Python 3.7
  still resolves governed script constants and static `python -c` payloads.
- [x] 1.17 Clear the remaining low-floor compat follow-ons by resolving
  `di_effect_core.result.outcomes` through explicit module imports instead of dotted package
  attributes on Python 3.6, and declaring the `dataclasses` backport for Python 3.6 CLI/doctor
  script loading so temporary Typer apps that use dataclass annotations stay importable on the
  declared support floor.
- [x] 1.18 Keep module-layout export-surface checks Python 3.6-safe by accepting `ast.Str`
  literals for `__all__` entries even when the interpreter exposes `ast.Constant`, so low-floor
  policy lanes keep reporting split-trigger findings instead of silently dropping export counts.
- [x] 1.19 Normalize module-layout path-glob regex generation across Python versions by collapsing
  Python 3.6-style escaped slashes before `**/` translation, so explicit package-directory target
  scans still match direct children such as `packages/demo.py` on the declared support floor.
- [x] 1.20 Keep semantic-identifier structured-key review Python 3.7-safe by reading legacy AST
  string nodes from exact-key literals without depending on newer literal node shapes, so low-floor
  policy lanes keep reporting unreviewed `owner`-style keys instead of silently dropping them.
- [x] 1.21 Let markdown-formatting helpers degrade cleanly when `mdformat` is unavailable on Python
  3.8 proof lanes, so taxonomy-overview and markdown-normalization scripts stay importable and fall
  back to stable raw content instead of crashing on missing formatter dependencies.
- [x] 1.22 Recover low-floor refactor-opportunity structural signals by deriving AST node end lines
  from descendant line numbers when `end_lineno` is unavailable, so Python 3.6 proof lanes keep
  detecting DRY duplicate kernels and semantic-clone candidates from real function spans.
- [x] 1.23 Close the last compat-lane follow-ons by replacing Python 3.6-incompatible
  `subprocess.run(capture_output=..., text=...)` usage in pipeline-spec import tests with explicit
  pipe configuration, widening governed script-coverage literal extraction to legacy AST string
  nodes on Python 3.7, and tokenizing module docstring spans when `end_lineno` is unavailable so
  docstring-closing-quote policy stays stable across low-floor AST layouts.
- [x] 1.24 Keep the governed script-coverage inventory type-safe under hosted policy lanes by
  explicitly narrowing untyped payload dicts before keyed access, so `ty` no longer reports
  `Never`-key lookups for governance, policy, pre-commit, and justfile script-reference rows.
- [x] 1.25 Close the final low-floor/runtime-governance follow-ons by bounding governed SSOT search
  candidate reads for Python 3.6 full-suite execution, replacing direct `time.time_ns()` usage in
  reusable hook/shadow helpers with version-compatible timestamp helpers, and resolving Click shell
  completion through governed import indirection so CLI framework policy stays green without
  regressing Python 3.6 completion generation.

---

## Validation

- [x] 2.1 Run `python scripts/checks/check_module_dependency_contracts.py`.
- [x] 2.2 Run targeted MCP/worktree unit tests without the global coverage gate.
- [x] 2.3 Run `python -m scripts.sync.sync_ci_templates --target gitlab --check`.
- [x] 2.4 Run targeted low-version validation in `python:3.6`, `python:3.7`, `python:3.8`, and
  `python:3.9` containers without the coverage gate to confirm compat-lane bootstrap before
  re-running hosted CI.
- [ ] 2.5 Push the task branch, verify the GitLab pipeline passes on the configured local runner,
  and archive the change after integration.

  - Follow-up: raise the repo OpenSpec smoke probe timeout budget to 60s so cold hosted
    `npx @fission-ai/openspec list --json` fallbacks do not fail the policy lane before the native
    bridge can return proof output.
  - Follow-up: keep the cross-platform compatibility checker and regex-heavy maintenance/check
    scripts importable on Python 3.6 by using `typing.Pattern[...]` / `typing.Match[...]` runtime
    annotations plus host-compatible compiled-regex type checks instead of direct `re.Pattern` /
    `re.Match` runtime references, so the compat matrix can import the fast test slice before
    execution.
  - Follow-up: bind semantic identifier review policy exports as real module globals instead of
    relying only on module-level `__getattr__`, so Python 3.6 compat lanes can import the review
    constants from `scripts.checks.check_semantic_identifier_review` and downstream public-import
    contract checks.
  - Follow-up: declare `PyYAML` as an explicit dev requirement and keep machine-doc schema checks
    importable without it at module import time, so Python 3.6 compat lanes do not fail the fast
    test slice before the YAML-backed machine-doc checker can run with its actual dependency set.
  - Follow-up: materialize `tests.unit.scripts` as a real test package with an `__init__.py` so
    Python 3.6 importlib-mode fast tests can resolve shared support modules such as
    `_pre_commit_hook_support` and `_run_policy_support` without namespace-package drift.
  - Follow-up: clear hosted-policy regressions exposed after the GitLab validator fallback change
    (`pydoclint` contract drift and CLI completion refresh).
  - Follow-up: scope the hosted GitLab docs proof lane to changed documentation paths so unrelated
    full-repository Markdown debt does not block runtime-convergence verification.
