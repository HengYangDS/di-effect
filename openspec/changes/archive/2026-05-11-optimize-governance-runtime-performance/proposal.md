# Proposal: optimize-governance-runtime-performance

---

## Why

Kernel-convergence governance runs were still spending too much wall time in full proof lanes and
uncached scans. The main hotspots were file-local checks that repeated expensive runtime setup for
every file, scanned every line even when the file content could not match the rule, or started a
fresh Python command-plane process for every CLI smoke entry.

During the same batch, validation exposed two governance hardening issues: extensionless Git hook
entrypoints were depending on a private hook-loading facade, and pytest's retained public report
could undercount the terminal-visible selected outcomes. Those issues affect trust in the same
closure loop and need to land with the performance work.

---

## What Changes

In scope:

- Make strict Markdown formatting reuse cached mdformat runtime/config state and use dynamic
  machine-scaled process chunks for multi-file checks.
- Make full module-layout file-local checks use dynamic process chunks while preserving topology
  validation and diagnostics.
- Add safe whole-content prefilters for command-literal and import-style scans so full runs avoid
  per-line regex work for files that cannot match.
- Add safe whole-file token prefilters before public-import, private-symbol, and module-dependency
  scans so full runs avoid AST or line-level work for files that cannot match.
- Add per-run module-dependency scan context caches so target-module resolution and module-scope
  matching are computed once per imported module/path instead of once per import occurrence.
- Add shared Python AST scan cache hardening so empty allowlists avoid path-relative checks and
  already absolute repo paths avoid repeated realpath cache keys.
- Cache public-import contract/style policy state per process so line scanners do not repeatedly
  parse the same TOML policy payload.
- Convert runtime-heavy TOML policy modules to lazy process-local loading while preserving
  analyzer-visible dynamic attributes for `from ... import POLICY_CONSTANT` callers.
- Add a private-symbol package ownership prefix index so full scans avoid repeated
  `resolve().relative_to()` checks for every package root and target file.
- Add a conservative source prefilter before pre-floor Python annotation compatibility walks so full
  syntax scans still parse every file but skip annotation visitors for files with no relevant
  annotation trigger tokens.
- Add a safe authority-token prefilter before Python portability authority wrapper scans so files
  without canonical portability targets or retired alias tokens avoid AST work.
- Expand pydoclint directory targets into file targets during execution so full runs can reuse the
  existing package-batched worker path while keeping directory-target cache eligibility unchanged.
- Tune CLI smoke large-scope default workers dynamically for batch-worker command-plane probes while
  preserving explicit environment overrides, entry-count caps, and isolated subprocess fallback.
- Add CLI smoke process-batch workers for command-plane probes so help checks can reuse one
  initialized runtime per worker chunk while preserving isolated fallback behavior.
- Remove the public hook-loading facade from extensionless Git hook entrypoints by keeping the
  minimal import-path bootstrap in each governed hook surface.
- Refresh the Git index after IDE settings sync writes so check mode observes current file metadata.
- Route hook runtime cache and lock files to registered `var/tools/autonomy/` state so pre-policy
  hook activity cannot recreate non-canonical `var/tools/autonomous/` residue.
- Make pytest retained reports derive public outcome and collection counts from terminal reporter
  stats when available.
- Route opportunity JSON and Markdown artifact check/write paths through the canonical artifact
  projection lifecycle.
- Harden root issue check tests and lazy policy modules so ruff, mypy, and ty warning sweeps report
  zero diagnostics on the changed Python scope.
- Canonicalize registered check command bindings on module `main` declarations and remove
  `CLI_CHECK` callable-attribute overrides from the command-plane registry and config-check
  extension defaults, with agent-directive governance blocking registry JSON regressions.
- Make Temporal runtime governance validate command-plane bindings through the registry lookup model
  instead of requiring duplicated dotted command ids inside extension JSON.
- Harden the packaged mypy runner against stale internal mypy cache crashes by retrying once with
  `--no-incremental` when mypy fails before producing regular diagnostics.
- Refresh full-scope MCP service evidence for the repo-local SSOT, runbook, control-plane, and
  OpenSpec bridges so full governance can prove MCP-sensitive changes.
- Add a command-surface MCP evidence refresh mode so full-scope evidence regeneration no longer
  depends on an ad hoc Python snippet.
- Skip close-first regression in changed-scope runs when the effective changed file set is empty,
  while preserving the regression in non-empty changed and full runs.
- Persist richer cache diagnostics in policy timing summaries and harden retired root-issue facade
  text probes as part of surface-migration closure.
- Make policy worker selection respect CPU affinity where available and give the changed-scope ty
  warning ratchet a stable runtime step identity.
- Allow repo-state cache owners to preserve hits across unrelated `HEAD` changes by comparing the
  cached and current commits on each owner's declared pathspec scope before paying full fingerprint
  or scan cost.
- Centralize affinity-aware CPU discovery and reuse it across policy, docs, tests, smoke, pydoclint,
  strict mdformat, module-layout, import-style, completions, and workflow parallelism.
- Add a strict mdformat failure hint that directs recovery through `di-effect docs format markdown`
  instead of raw `mdformat`.
- Route repeated human-readable structured report emission through the shared structured-report
  owner and harden convergence shape against direct `emit_report(render_report_payload(...))`
  bypasses.
- Collapse Temporal Typer command `main` wrappers to canonical `typer_app_main(app)` bindings and
  harden convergence shape against local wrapper functions.
- Centralize declaration-test patching so RootIssueCheck tests update both the declaration object
  and any bound command entrypoint alias together.
- Route Temporal governance text reads and related registry-cache tests through canonical text/JSON
  boundary helpers so closure profiles cannot regress to direct file IO.
- Add focused tests and validation evidence for the changed behavior.

Out of scope:

- Changing policy rule semantics, command names, or diagnostic wording.
- Introducing wrapper or facade modules for Git hook bootstrap.
- Replacing current policy profiles or making remote publication changes for `task/*`.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=governance-runtime-performance; reuse=extend; change=repo proof
  lanes may use dynamic machine-scaled process chunking, cached runtime setup, safe content
  prefilters, canonical command-plane `main` check bindings, direct Typer app-main bindings, and
  registry-model validation instead of duplicated command-id tokens while preserving stable
  diagnostics, cache semantics, and CLI entrypoints; facet:lifecycle=runtime,validation;
  facet:surface=cli; facet:consumer=human,agent; facet:authority=repo-local
- `control-plane-coordination`: subject=governance-runtime-hardening; reuse=extend;
  change=repo-local hook and IDE coordination entrypoints must avoid private facade imports and keep
  Git-observed metadata fresh after generated IDE settings writes; facet:lifecycle=runtime;
  facet:surface=cli; facet:consumer=human,agent; facet:authority=repo-local
- `output-governance`: subject=pytest-retained-report-counts; reuse=extend; change=retained pytest
  public reports may derive collection and outcome counts from terminal reporter stats so persisted
  evidence matches terminal-visible results, and repeated structured-report emission must use the
  shared output owner instead of open-coding render-plus-emit protocols; facet:lifecycle=runtime;
  facet:surface=cli; facet:consumer=human,agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/strict/modes/mdformat.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/mdformat.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/runtime.py`
  - Private symbol access policy surface: `boundaries/privacy/symbol_access.py`
  - Public-import policy surface: `imports/public.py`
  - Public-import policy loading: `contracts/imports/public/loading/{contracts,style}.py`
  - Module-dependency contract surface: `contracts/dependencies/modules.py`
  - Shared Python AST scan helpers: `repo/python_ast/{collectors,files}.py`
  - Python portability authority surface: `portability/capability_authority.py`
  - pre-floor Python compatibility surface: `checks/cli/portability/runtime-floor.py`
  - Pydoclint CLI surface: `python/cli/pydoclint.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/smoke/execution.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/smoke/reporting.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/smoke/version.py`
  - `packages/di-effect-cli/src/di_effect_cli/doctor/runtime/_smoke/batch_worker.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/smoke/reporting.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/cli/reporting/structured.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/convergence/shape.py
    ```

  - Command-literals policy surface: `command_surfaces/literals.py`
  - Import-style policy surface: `imports/style.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py`
  - `.githooks/commit-msg`
  - `.githooks/post-checkout`
  - `.githooks/post-merge`
  - `.githooks/post-rewrite`
  - `.githooks/pre-commit`
  - `.githooks/pre-push`
  - `.githooks/prepare-commit-msg`
  - `.githooks/_hook/repo/loading.py`
  - `.githooks/_pre_commit/entrypoint.py`
  - `.githooks/_pre_push/entrypoint.py`
  - `.config/ide/pycharm/vcs.xml`
  - `docs/guides/reference/autonomous-execution.md`
  - `tests/_pytest_reporting_helpers.py`
  - `tests/conftest.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/boundaries/privacy/test_symbol_access.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/imports/test_public.py`
  - `tests/unit/di_effect_tooling/repo/policy/contracts/test_module_dependency_contracts.py`
  - Python portability authority wrapper tests under
    `tests/unit/di_effect_tooling/repo/policy/checks/cli/portability/`
  - `tests/unit/di_effect_tooling/repo/runtime/checks/cli/smoke/test_execution.py`
  - `tests/unit/di_effect_tooling/repo/runtime/checks/cli/smoke/test_reporting.py`
  - `tests/unit/di_effect_tooling/repo/runtime/changed_scope/test_governance_facts.py`
  - `tests/unit/di_effect_tooling/repo/runtime/skill_activation/test_authority.py`
  - `tests/unit/di_effect_tooling/repo/runtime/skill_activation/test_payload.py`
  - `tests/unit/di_effect_tooling/repo/workspace/ide/test_control.py`
  - `tests/unit/di_effect_tooling/repo/test_githook_entrypoint_surfaces.py`
  - `tests/unit/di_effect_tooling/repo/test_githooks_command_plane.py`
  - `tests/unit/di_effect_tooling/test_pytest_report_terminal_counts.py`
  - Temporal runtime command entrypoints under `repo/temporal_runtime/**/__main__.py`
  - Control-plane focus runtime reporting under `di_effect_cli/control_plane/commands/operations/`
  - RootIssueCheck reporting test support under
    `tests/unit/di_effect_tooling/repo/policy/checks/cli/`
  - OpenSpec delta: `proof-lane-execution`
  - OpenSpec delta: `control-plane-coordination`
  - OpenSpec delta: `output-governance`

- Interfaces, migrations, or operational risks:

  - The new process-pool paths only activate for multi-file lanes and fall back to serial execution
    when fork context is unavailable or the target set is small.
  - Worker counts are host-scaled by default, tuned for the current batch-worker runtime shape, and
    remain overrideable with lane-specific environment variables.
  - Content prefilters are conservative and must only skip files when none of the rule-specific
    trigger tokens are present.
