# Proposal: optimize-governance-runtime-performance

---

## Why

Kernel-convergence governance runs were still spending too much wall time in full proof lanes and
uncached scans. The main hotspots were file-local checks that repeated expensive runtime setup for
every file or scanned every line even when the file content could not match the rule.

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
- Tune CLI smoke large-scope default workers dynamically for subprocess-startup-bound checks while
  preserving explicit environment overrides and entry-count caps.
- Remove the public hook-loading facade from extensionless Git hook entrypoints by keeping the
  minimal import-path bootstrap in each governed hook surface.
- Refresh the Git index after IDE settings sync writes so check mode observes current file metadata.
- Make pytest retained reports derive public outcome and collection counts from terminal reporter
  stats when available.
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
  lanes may use dynamic machine-scaled process chunking, cached runtime setup, and safe content
  prefilters while preserving stable diagnostics, cache semantics, and CLI entrypoints;
  facet:lifecycle=runtime,validation; facet:surface=cli; facet:consumer=human,agent;
  facet:authority=repo-local
- `control-plane-coordination`: subject=governance-runtime-hardening; reuse=extend;
  change=repo-local hook and IDE coordination entrypoints must avoid private facade imports and keep
  Git-observed metadata fresh after generated IDE settings writes; facet:lifecycle=runtime;
  facet:surface=cli; facet:consumer=human,agent; facet:authority=repo-local
- `output-governance`: subject=pytest-retained-report-counts; reuse=extend; change=retained pytest
  public reports may derive collection and outcome counts from terminal reporter stats so persisted
  evidence matches terminal-visible results; facet:lifecycle=runtime; facet:surface=cli;
  facet:consumer=human,agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/strict/modes/mdformat.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/mdformat.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/runtime.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/smoke/execution.py`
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
  - `.config/ide/pycharm/vcs.xml`
  - `tests/_pytest_reporting_helpers.py`
  - `tests/conftest.py`
  - `tests/unit/di_effect_tooling/repo/runtime/checks/cli/smoke/test_execution.py`
  - `tests/unit/di_effect_tooling/repo/workspace/ide/test_control.py`
  - `tests/unit/di_effect_tooling/repo/test_githook_entrypoint_surfaces.py`
  - `tests/unit/di_effect_tooling/repo/test_githooks_command_plane.py`
  - `tests/unit/di_effect_tooling/test_pytest_report_terminal_counts.py`
  - OpenSpec delta: `proof-lane-execution`
  - OpenSpec delta: `control-plane-coordination`
  - OpenSpec delta: `output-governance`

- Interfaces, migrations, or operational risks:

  - The new process-pool paths only activate for multi-file lanes and fall back to serial execution
    when fork context is unavailable or the target set is small.
  - Worker counts are host-scaled by default and remain overrideable with lane-specific environment
    variables.
  - Content prefilters are conservative and must only skip files when none of the rule-specific
    trigger tokens are present.
