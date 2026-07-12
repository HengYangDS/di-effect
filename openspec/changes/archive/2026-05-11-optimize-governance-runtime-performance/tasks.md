# Tasks: optimize-governance-runtime-performance

---

## Status

- State: archived
- Progress: 95/95 completed
- Last Updated: 2026-05-11

---

## Change Preparation

- [x] 0.1 Confirm the batch is scoped to kernel-convergence governance runtime performance and
  validation hardening.
- [x] 0.2 Route proof-lane runtime optimization to `proof-lane-execution`.
- [x] 0.3 Route hook/IDE runtime hardening to `control-plane-coordination`.
- [x] 0.4 Route retained pytest report count correction to `output-governance`.

---

## Implementation

- [x] 1.1 Cache mdformat runtime handles and TOML option reads per process.
- [x] 1.2 Add dynamic process chunking for strict mdformat multi-file runs.
- [x] 1.3 Add dynamic process chunking for full module-layout file-local checks.
- [x] 1.4 Add conservative content prefilters for command-literal scans.
- [x] 1.5 Add a cheap no-`from` prefilter for import-style scans.
- [x] 1.6 Remove the public hook-loading facade and inline minimal hook entrypoint bootstrap.
- [x] 1.7 Refresh Git index metadata after IDE settings sync writes.
- [x] 1.8 Make retained pytest reports use terminal reporter stats for public counts.
- [x] 1.9 Add focused tests for IDE sync Git-index refresh and pytest report counts.
- [x] 1.10 Add dynamic process chunking for import-style full scans while keeping small scopes
  serial.
- [x] 1.11 Narrow text-boundary JSON-write and retired-module source filters.
- [x] 1.12 Tune CLI smoke large-scope default jobs dynamically for command-plane smoke proof lanes.
- [x] 1.13 Add conservative token prefilters before public-import, private-symbol, and
  module-dependency full scans.
- [x] 1.14 Move hook runtime cache and lock paths to the registered `var/tools/autonomy/` subject so
  hooks no longer recreate non-canonical `var/tools/autonomous/` state.
- [x] 1.15 Add a conservative authority-token prefilter before Python portability authority AST
  scans.
- [x] 1.16 Add CLI smoke process-batch workers so command-plane help probes can reuse one
  initialized runtime per worker chunk.
- [x] 1.17 Route opportunity JSON/Markdown artifact check/write paths through canonical artifact
  projections.
- [x] 1.18 Retune CLI smoke large-scope default workers for process-batch command-plane probes and
  report neutral probe timing instead of per-entry subprocess timing.
- [x] 1.19 Add per-run module-dependency scan context caches for target module resolution and
  module-scope lookup.
- [x] 1.20 Remove empty-allowlist path-relative overhead and avoid realpath cache keys for already
  absolute repo Python AST scan paths.
- [x] 1.21 Cache public-import contract and style policy state per process.
- [x] 1.22 Add a package ownership prefix index for private-symbol access scans.
- [x] 1.23 Add a conservative source prefilter before pre-floor Python annotation compatibility AST
  walks.
- [x] 1.24 Expand pydoclint directory targets to package-batched file targets during execution while
  preserving directory-target cache eligibility semantics.
- [x] 1.25 Emit targeted sequential policy progress before preflight-cache probes and persist the
  latest policy timing summary as JSON.
- [x] 1.26 Extend generated-artifact reprobe coverage to quality-tool inventory sync/check pairs.
- [x] 1.27 Harden command-plane registry tests against removed root-issue facade regressions.
- [x] 1.28 Remove unreferenced convergence-residue modules and retire their stale live authority
  references.
- [x] 1.29 Add deleted-path-aware changed/full scope materialization so removed files do not force
  stale or missed governance work.
- [x] 1.30 Add repo-state preflight cache hits for compliance reports, quality inventory, strict
  audits, command literals, and JSON rendering.
- [x] 1.31 Add policy timing trend summaries and retired policy-check facade residue closure.
- [x] 1.32 Harden explicit Markdown selector resolution so
  `di-effect docs format markdown <openspec-file>` and other explicit repo Markdown paths are not
  silently discarded by the default `docs/` root filter.
- [x] 1.33 Preserve static analyzer visibility for lazy TOML policy constants by exposing
  source-level dynamic `__getattr__` bindings and tightening test-only monkeypatch type boundaries.
- [x] 1.34 Harden lazy work-tracking policy constants with analyzer-visible `TYPE_CHECKING`
  declarations for full-scope MCP/work-tracking callers.
- [x] 1.35 Collapse packaged mypy execution onto the policy cache owner by disabling mypy's parallel
  incremental cache with `--no-incremental`.
- [x] 1.36 Add an explicit `skip_when_no_changed_files` policy-step contract and apply it to the
  kernel-convergence close-first regression so empty changed-scope runs do not pay fixed pytest
  startup cost.
- [x] 1.37 Extend policy timing telemetry with cache-miss candidate counts plus slowest executed and
  cached step projections.
- [x] 1.38 Add `di-effect repo check mcp service-evidence --refresh` to regenerate read-only MCP
  service evidence for required SSOT, runbook, control-plane, and OpenSpec services.
- [x] 1.39 Harden surface-migration closure with source/registry text probes for retired root-issue
  facade call and registry residue.
- [x] 1.40 Give the changed-scope ty warning ratchet a stable `python.ty` step identity and heavy
  resource classification for policy timing and scheduling.
- [x] 1.41 Make policy parallel worker selection respect process CPU affinity when the host exposes
  an affinity-limited CPU set.
- [x] 1.42 Add a reusable repo-state scope contract so cache owners can keep hits across unrelated
  `HEAD` changes when dirty-state tokens match and scoped git pathspecs show no committed changes.
- [x] 1.43 Route strict mdformat, module-layout, import-style, pydoclint, CLI smoke, docs, test
  suite, completions, workflow, and policy worker decisions through a shared affinity-aware CPU
  helper.
- [x] 1.44 Harden strict mdformat failures with a repo-wrapper hint so raw `mdformat` cannot
  silently become the recommended recovery path.
- [x] 1.45 Remove residual `CLI_CHECK` callable-attribute overrides from command-plane check
  registry entries and extension defaults so registered checks bind through canonical module `main`
  declarations, and add agent-directive governance to reject raw registry JSON regressions.
- [x] 1.46 Make Temporal runtime governance validate required command bindings through the
  command-plane registry model instead of duplicated dotted id tokens in extension JSON.
- [x] 1.47 Add a shared structured-report emitter for repeated human-readable structured reports and
  move control-plane focus reporting onto that owner.
- [x] 1.48 Extend convergence-shape governance to reject direct structured-report emission bypasses
  and Typer `main` wrapper copies outside canonical entrypoint owners.
- [x] 1.49 Collapse Temporal Typer command entrypoints to direct app-main bindings and centralize
  RootIssueCheck declaration test patching across declaration objects plus bound entrypoint aliases.
- [x] 1.50 Route Temporal governance text caching through `read_text_lines` and registry-cache JSON
  fixture writes through the tests JSON helper.

---

## Validation

- [x] 2.1 Run focused ruff format/check on touched Python and hook files.
- [x] 2.2 Run focused pytest for mdformat, strict audits, command literals, import style, module
  layout, IDE sync, and pytest reporting.
- [x] 2.3 Run focused text-boundary, command-literals, import-style, execution-boundary, githook,
  and var-layout checks.
- [x] 2.4 Run OpenSpec change-completeness and official validation.
- [x] 2.5 Run `kernel-convergence-quick`.
- [x] 2.6 Run full cached and uncached kernel-convergence closure profiles, then inspect timing
  reports for remaining hotspots.
- [x] 2.7 Run focused CLI smoke unit tests and no-cache smoke execution with the dynamic large-scope
  worker default.
- [x] 2.8 Run focused unit tests and full public-import, private-symbol, and module-dependency
  checks for the additional prefilters.
- [x] 2.9 Run var-layout validation after normalizing the stale non-canonical hook runtime tree.
- [x] 2.10 Run focused Python portability authority unit tests and changed policy after adding the
  authority-token prefilter.
- [x] 2.11 Run focused CLI smoke unit tests and full no-cache CLI smoke with batch workers enabled.
- [x] 2.12 Run focused opportunity command tests and opportunity artifact check commands, refreshing
  stale local refactor weights.
- [x] 2.13 Run CLI smoke worker-count timing sweeps, cache-hit verification, and batch-disabled
  fallback verification after the process-batch worker change.
- [x] 2.14 Run focused ruff, mypy, ty, and unit tests for module-dependency, text-boundary,
  public-import, private-symbol, pre-floor Python, and pydoclint optimizations.
- [x] 2.15 Rerun `kernel-convergence-quick` and closure profiles after the latest optimization
  batch.
- [x] 2.16 Run focused pytest without coverage, ruff check, ruff format check, and official focused
  mypy for the final non-integration sweep.
- [x] 2.17 Run removed root-issue facade exact probes and 11 semantic CLI smoke commands after the
  final registry hardening.
- [x] 2.18 Rerun final `kernel-convergence-quick`, cached closure, and uncached closure profiles:
  quick 107 steps wall 45.61s; cached full 160 steps wall 107.47s; uncached full 160 steps wall
  100.95s.
- [x] 2.19 Run focused lint/compile/unit checks, `kernel-convergence-quick`, and full uncached
  closure after the final dead-module deletion sweep: quick 113 steps wall 36.63s; uncached full 160
  steps wall 102.50s.
- [x] 2.20 Run focused githook, timing-trend, surface-migration closure, command-plane registry,
  deleted-scope, CLI-smoke, compliance, inventory, strict-audit, command-literal, JSON-rendering,
  preflight, ruff, and root-facade exact-probe validation after the P0-P9 batch.
- [x] 2.21 Record the P0-P10 integration-candidate baseline and residual-hotspot decision: changed
  quick 136 steps wall 71.98s, step sum 139.52s, cache 0/136; full quick 161 steps wall 68.50s, step
  sum 115.49s, cache 25/161 (15.5%); local-only runtime convergence commit `d307e6891`; remaining
  full hotspots are reporting/proof lanes already covered by repo-state caches, host-scaled worker
  selection, and retired-facade regression probes.
- [x] 2.22 Run P7 warning/debt sweep for the OpenSpec documentation update: `git diff --check`,
  retired `root_issues` exact probes, and
  `di-effect repo openspec official validate --changes optimize-governance-runtime-performance` all
  pass.
- [x] 2.23 Run targeted selector-hardening validation: ruff on the changed scan runtime/tests,
  focused pytest for docs-quality scan runtime and markdown preflight cache probes, and
  `di-effect docs format markdown --check` against the OpenSpec change files all pass.
- [x] 2.24 Run P5/P6 validation for docs quality runtime, Markdown/OpenSpec selectors, strict
  audits, JSON rendering, and quality inventory repo-state cache paths; all focused tests and
  command surfaces pass.
- [x] 2.25 Run P7 warning/debt sweep after lazy policy static-visibility fixes: ruff, module-layout,
  mypy no-daemon, ty warn-only, `git diff --check`, MCP evidence, semantic-review stale probes, and
  retired root-facade exact probes all pass.
- [x] 2.26 Run P8 dynamic parallelism validation for policy worker decisions, CLI-smoke worker
  selection/reporting, import-style dynamic workers, and pydoclint CPU-derived workers; 43 focused
  unit tests pass.
- [x] 2.27 Run focused validation for mypy cache-owner convergence and lazy work-tracking static
  visibility: mypy command surface, ty target checks, ruff, module-layout, and 20 mypy runtime unit
  tests pass.
- [x] 2.28 Generate fresh MCP evidence for `di-effect-ssot`, `di-effect-runbook`,
  `di-effect-control-plane`, and `openspec`, then validate
  `di-effect repo check mcp service-evidence`.
- [x] 2.29 Run final P10 governance profiles: changed quick 122 steps wall 37.29s step sum 78.09s
  cache 17/122; full quick 161 steps wall 72.36s step sum 126.35s cache 32/161.
- [x] 2.30 Commit the P0-P10 convergence batch locally as
  `ca4534322 perf(repo): complete kernel convergence governance optimization`, then run post-commit
  whitespace, retired-facade, Markdown selector, OpenSpec validation, and changed quick probes.
- [x] 2.31 Run focused P13-P20 validation: 56 unit tests pass, ruff check/format pass on touched
  runtime surfaces, and `repo check mcp service-evidence --refresh --service ... --any-age` passes
  for all four MCP services.
- [x] 2.32 Run final P13-P20 changed/full governance profiles and record the resulting timing
  baseline: changed quick 108 steps wall 27.81s step sum 61.41s cache 16/108; full quick 159 steps
  wall 85.31s step sum 138.43s cache 21/159.
- [x] 2.33 Run focused repo-state, strict-audit preflight, dynamic worker, pydoclint, docs path,
  CLI-smoke, and policy execution-control validation; 69 focused tests plus 12 affinity/repo-state
  tests pass, and touched-surface ruff check passes.
- [x] 2.34 Run final cross-HEAD cache-scope changed/full governance profiles and record the
  resulting timing baseline: changed quick 142 steps wall 42.52s step sum 101.53s cache 20/142; full
  quick 161 steps wall 132.78s step sum 256.13s cache 7/161. The final sweep also normalized 739
  module-layout files after full-scope module-layout was triggered, removed scoped mypy
  unused-config warning noise, and verified 54 focused runtime/unit tests.
- [x] 2.35 Run command-plane registry focused validation after callable binding convergence and
  assert scoped issue-check and root-issue family specs bind through `main`; latest focused
  registry/Temporal/directive tests pass 29 cases, registry JSON override scan has no
  `callable_attr: CLI_CHECK` hits, and measured evidence is: registry load plus five Temporal
  lookups wall 0.045s, Temporal governance 1.09s, agent-directives 2.60s, json-rendering
  changed/full 0.30s/2.26s, format-selection changed/full 0.30s/0.32s, module-layout changed
  no-cache 0.41s, convergence-shape full 3.13s, command-literals changed/full 0.30s/2.73s.
- [x] 2.36 Run Temporal runtime governance after registry-model validation so the closure profile no
  longer fails on command-policy mismatch residue.
- [x] 2.37 Run focused ruff, module-layout, governed-python, 333 changed-scope unit tests, and
  control-plane focus plus Temporal command help smokes after structured-report and entrypoint
  convergence.
- [x] 2.38 Run strict convergence-shape and convergence-volume after the wrapper/report hardening:
  shape reports every tracked copy counter at 0; volume reports net -32036 with
  `packages/di-effect-tooling +99695` under the strict owner budget.
- [x] 2.39 Run generated inventory, docs inventory, docs artifact control, agent directives,
  handoff-recovery, OpenSpec checks, and closure-profile validation for the final convergence batch.
- [x] 2.40 Run text-boundary, pre-floor Python compatibility, strict-audits, focused Temporal
  governance and registry-cache tests, and DocOS registry sync after the closure profile exposed
  those residual debts.

---

## Closeout

- [x] 3.1 Archive the OpenSpec change after the task branch is integrated.
