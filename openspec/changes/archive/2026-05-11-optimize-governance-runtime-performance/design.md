# Design: optimize-governance-runtime-performance

---

## Context

Kernel-convergence proof runtime is dominated by repeated file-local work and repeated command-plane
startup. The slow paths in this batch were strict mdformat, full module-layout checks,
command-literal scanning, import-style scanning, and CLI smoke. The checks are semantically simple
at the file or command-entry level, but the previous implementations paid repeated setup, per-line
scan, parse, or Python startup costs across the whole repository.

The repository also rejects host-specific bootstrap truth. That matters for Git hook entrypoints:
keeping a public facade in `.githooks/_hook/repo/loading.py` made extensionless hook scripts depend
on a private helper package even though the bootstrap need is tiny and local to each hook surface.

---

## Goals / Non-Goals

**Goals:**

- Reduce full and uncached governance wall time without changing policy semantics.
- Use host-scaled dynamic parallelism instead of fixed worker counts.
- Keep changed-only lanes fast and avoid process-pool overhead for small target sets.
- Preserve diagnostics, ordering expectations, and cache contracts.
- Remove hook bootstrap facade usage from extensionless Git hook entrypoints.
- Persist public pytest counts that match terminal-visible pytest stats.

**Non-Goals:**

- Replace the policy runner, profile model, or command surface.
- Convert rule implementations to a new parsing framework.
- Add new Git hook wrapper modules or host-specific canonical roots.
- Publish or promote the task branch.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes` proposal, design, task, and spec-delta workflow.
  - Official OpenSpec validation through `di-effect repo openspec official validate --changes`.

- Repo-local extensions retained:

  - Repo policy profiles `kernel-convergence-quick`, `kernel-convergence-closure`, and
    `kernel-convergence-closure-uncached`.
  - Repo-local proof lanes for strict docs audits, module layout, command literals, import style,
    hook boundary checks, and pytest retained reports.

- Rejected parallel workflow:

  - Do not add a shared hook bootstrap facade module to satisfy duplicated hook startup code; the
    repository policy prefers direct extensionless entrypoint bootstrap over a public-private alias
    layer.

---

## Decisions

- Strict mdformat caches mdformat imports and TOML options per process, then uses process chunks for
  larger file lists. This avoids repeated SDK import/config work and lets full audits use available
  CPU without overcommitting the host.
- Module-layout full checks parallelize only the file-local checks. Topology checks stay in the
  parent process because they reason across the selected path set.
- Command-literal scanning reads text once with the governed text-boundary helper and applies a
  conservative content prefilter before expensive per-line pattern scans.
- Public import, private-symbol, and module-dependency checks apply conservative whole-file token
  prefilters before line-level or AST scanning so files that cannot produce diagnostics avoid parse
  work.
- Python portability authority scans apply the same pattern with canonical authority and retired
  alias tokens before wrapper AST analysis.
- Import-style scanning skips files that contain no `from` import token before markdown/code
  specific scanning, and full scans may use the same host-scaled process chunking pattern as other
  file-local proof lanes.
- CLI smoke uses a dynamic large-scope worker default tuned for process-batch command-plane probes.
  Large scopes reserve host CPU capacity and keep a hard cap because each worker initializes a
  reusable command-plane runtime; small and medium scopes keep conservative caps, and every run
  remains capped by entry count plus the explicit environment override.
- CLI smoke command-plane probes can run through process-batch workers that initialize the Typer
  command-plane runtime once per worker chunk. Timeout-bound runs and non-command-plane entries keep
  the isolated subprocess path, batch workers reset cwd/environment around each probe, and batch
  worker failures fall back to isolated entry checks.
- Text-boundary collectors use narrower source filters for JSON file-write and retired-module
  surface checks so they avoid parsing files that cannot contain those issue families.
- Hook entrypoints inline only the minimal import-path setup they require. This deliberately
  duplicates a tiny bootstrap block to avoid retaining an authority-confusing facade.
- Hook runtime cache and lock paths use the registered `var/tools/autonomy/` runtime subject instead
  of recreating the non-canonical `var/tools/autonomous/` tree during policy runs.
- Opportunity artifact commands construct JSON and Markdown outputs as canonical artifact
  projections, so check and write modes share one comparison/rendering path and one report contract.
- Command-plane check registry entries rely on the canonical module `main` declaration. Registry
  entries and extension defaults do not carry `CLI_CHECK` callable-attribute overrides as
  compatibility residue for issue-check declarations, and agent-directive governance blocks the
  override from returning in registry JSON.
- Temporal runtime governance validates required runtime commands through the command-plane lookup
  model. It does not require extension JSON to duplicate dotted tool ids that are already derived
  from the registry path arrays.
- IDE settings sync refreshes the Git index after writes, and tests inject the Git runner so the
  behavior is covered without shelling out in unit tests.
- Pytest retained report finalization accepts terminal reporter stats and uses them as the public
  count source when available, while preserving the previous in-memory fallback for direct unit use.
- Runtime-heavy TOML policy modules expose lazy attributes through source-level `__getattr__`
  functions typed as dynamic values. This keeps process startup and cache-hit preflights cheap
  without hiding policy constants from static analyzers or direct import callers.

---

## Risks / Trade-offs

- Process pools can be slower for small target sets. Mitigation: changed-only and small runs stay
  serial, and worker counts are capped by target count.
- Fork-based parallelism is not universal. Mitigation: the runtime checks start-method support and
  falls back to serial execution when fork is unavailable.
- Content prefilters can create false negatives if triggers are incomplete. Mitigation: trigger
  tokens are deliberately broader than the final regex rules and focused tests cover governed
  command-literal behavior.
- CLI smoke worker reuse can expose hidden assumptions that each command owns a real process
  stdout/stderr or mutable process state. Mitigation: batch workers capture text plus binary
  `.buffer` writes, reset cwd/environment around each probe, and retain the old isolated subprocess
  path for timeout-bound runs and worker infrastructure failures.
- Inlined hook bootstrap repeats a small code block. Mitigation: this is intentional because it
  keeps each extensionless hook entrypoint self-contained and avoids another public facade.

---

## Migration Plan

- Land runtime optimizations for strict mdformat, module layout, command literals, and import style.
- Land hook bootstrap hardening and remove the public hook-loading function.
- Land IDE sync Git-index refresh and pytest retained-count fixes with unit tests.
- Run focused unit tests and changed/full governance profiles, including CLI smoke no-cache
  coverage, cache-hit coverage, batch-disabled fallback coverage, and worker-count timing sweeps for
  the dynamic worker default.
- Inspect timing reports for remaining hotspots after this batch.

## Latest Baseline and Residual Hotspots

- Integration-candidate commit `d307e6891` keeps the runtime convergence work local to
  `task/kernel-convergence`; no `task/*` remote publication is part of this change.
- Changed quick profile baseline: 136 steps, 71.98s wall, 139.52s step sum, 0/136 cache hits. The
  slowest changed steps are text-boundary usage, close-first regression, module-dependency
  contracts, agent directives, Python portability authority, package-import contracts,
  public/private alias boundary, and module layout.
- Full quick profile baseline: 161 steps, 68.50s wall, 115.49s step sum, 25/161 cache hits (15.5%).
  The remaining full hotspots are quality inventory, compliance report generation, command-literal
  checks, close-first regression, semantic identifier review, docstring coverage, process-lifecycle
  governance, and tool-stack drift.
- Dynamic parallelism is intentionally host-scaled rather than fixed: file-local proof lanes and
  CLI-smoke batch workers derive worker counts from available CPU, cap by target count and lane
  shape, and retain explicit environment overrides for reproducible sweeps.
- The full-mode residual hotspots are now dominated by required reporting, proof, or cross-file
  governance work. Further low-risk reductions in this change are limited to cache-hit correctness,
  target materialization, and worker selection; deeper cuts would require a separate semantic
  redesign of reporting inventories or proof-lane composition.
- Cache correctness and regression hardening are covered by repo-state preflight cache hits for
  compliance, quality inventory, strict audits, command literals, and JSON rendering; deleted-scope
  materialization tests; command-plane registry catalog tests; and exact probes that forbid the
  retired `root_issues` facade.
- The warning sweep exposed a formatter reachability gap: explicit OpenSpec Markdown paths passed to
  `di-effect docs format markdown` were still filtered through the default `docs/` root. The
  selector now keeps the docs-only default for empty path sets, but explicit repo Markdown files and
  directories resolve from the repository root so governance docs can be checked without falling
  back to private formatter APIs.
- Latest changed quick validation after the lazy-policy and root-facade batch: 122 steps, 58.63s
  wall, 149.12s step sum, 2/122 cache hits. The remaining changed hotspots are still proof-lane
  scanners rather than fixed worker-count bottlenecks.
- The latest warning/debt sweep reduced changed-scope ty diagnostics from 43 to 0 by typing lazy
  policy `__getattr__` returns as dynamic values and casting test-only monkeypatch helpers at their
  boundary. Ruff, module-layout, mypy no-daemon, ty warn-only, `git diff --check`, and retired
  root-facade exact probes all pass after the fix.
- Dynamic parallelism coverage now directly asserts CPU-scaled policy worker decisions, mode and
  resource caps, CLI-smoke large-scope default workers, worker telemetry propagation, import-style
  dynamic overrides, and pydoclint CPU-derived worker counts.
- Final P10 validation after the cache-crash hardening and full-scope MCP evidence regeneration:
  changed quick 122 steps, 37.29s wall, 78.09s step sum, 17/122 cache hits; full quick 161 steps,
  72.36s wall, 126.35s step sum, 32/161 cache hits.
- Mypy is now hardened against a stale internal cache assertion path by capturing the first mypy run
  and retrying once with `--no-incremental` only when the output is an internal traceback/assertion,
  preserving normal diagnostic failures.
- Full-scope MCP evidence is generated through read-only server tool calls for `di-effect-ssot`,
  `di-effect-runbook`, `di-effect-control-plane`, and `openspec`, then validated through the
  standard service-evidence gate.
- Post-commit changed-scope runs now skip the close-first regression when the effective changed
  scope is empty, preserving the close-first proof for non-empty changed and full runs while
  removing the fixed pytest startup cost from clean worktree probes.
- Policy timing summaries now expose cache-miss candidate counts and persist slowest executed vs.
  cached step lists, so cache regressions can be diagnosed from the standard timing JSON instead of
  ad hoc log inspection.
- MCP evidence refresh is now a command-surface mechanism:
  `di-effect repo check mcp service-evidence --refresh` invokes read-only SSOT, runbook,
  control-plane, and OpenSpec tools for the required services before applying the normal evidence
  gate.
- Dynamic policy parallelism now uses CPU affinity when available, so container or CI CPU limits
  reduce worker selection before resource and mode caps are applied.
- The ty warning ratchet has a stable `python.ty` step identity and heavy-resource classification,
  and surface-migration closure now fails closed on retired root-issue facade text residue as well
  as retired files/directories.
- Repo-state cache hits now compare scoped dirty tokens separately from `HEAD`. When dirty-state
  tokens match but `HEAD` changes, cache owners ask git whether the cached and current commits
  differ under their declared pathspecs before falling back to expensive fingerprints or full scans.
  This applies to strict audits, reporting/inventory gates, JSON rendering, command literals, module
  layout, text boundary, and portability preflights.
- Affinity-aware CPU selection is now centralized in the shared runtime parallel support layer and
  reused by policy execution, strict mdformat, module layout, import style, pydoclint, CLI smoke,
  documentation, test-suite, completions, and generic workflow step parallelism.
- Portability-import runtime cache persistence now records repo-state on cold successful cache
  writes, so the next run can use scoped repo-state validation before falling back to fingerprint
  comparison.
- Strict mdformat failures now point operators back to `di-effect docs format markdown` so the
  repository wrapper remains the recovery mechanism for thematic-break normalization and other local
  Markdown conventions.
- Final cross-HEAD cache-scope validation after lazy-policy static visibility, strict mdformat
  wrapper convergence, affinity-aware shared CPU selection, scoped mypy warning suppression, and
  full module-layout normalization: changed quick 142 steps, 42.52s wall, 101.53s step sum, 20/142
  cache hits; full quick 161 steps, 132.78s wall, 256.13s step sum, 7/161 cache hits.
- The final warning/debt sweep eliminated package-scope ty diagnostics and scoped mypy unused-config
  warnings. Full-scope module-layout was normalized with the repository normalizer after policy
  inputs correctly triggered a full layout scan.
- Command registry convergence now removes residual `CLI_CHECK` callable-attribute overrides from
  the generated catalog and config-check extension defaults. Registry tests assert the canonical
  `main` binding, and agent-directive governance scans raw registry JSON so future root-issue or
  policy-check declarations cannot reintroduce that parallel callable surface silently.
- Temporal runtime governance now checks required Temporal command ids against the loaded
  command-plane registry instead of text-scanning the extension JSON for duplicated dotted ids. This
  keeps the path-array registry manifest as the single command identity source and prevents
  governance from forcing redundant metadata back into the extension file.

---

## Open Questions

- None.
