# Design: optimize-governance-runtime-performance

---

## Context

Kernel-convergence proof runtime is dominated by repeated file-local work. The slow paths in this
batch were strict mdformat, full module-layout checks, command-literal scanning, and import-style
scanning. The checks are semantically simple at the file level, but the previous implementations
paid repeated setup and per-line scan costs across the whole repository.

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
- Import-style scanning skips files that contain no `from` import token before markdown/code
  specific scanning, and full scans may use the same host-scaled process chunking pattern as other
  file-local proof lanes.
- CLI smoke uses a dynamic large-scope worker default that can modestly exceed CPU count for
  subprocess-startup-bound checks, while small and medium scopes keep conservative caps and every
  run remains capped by entry count plus the explicit environment override.
- Text-boundary collectors use narrower source filters for JSON file-write and retired-module
  surface checks so they avoid parsing files that cannot contain those issue families.
- Hook entrypoints inline only the minimal import-path setup they require. This deliberately
  duplicates a tiny bootstrap block to avoid retaining an authority-confusing facade.
- IDE settings sync refreshes the Git index after writes, and tests inject the Git runner so the
  behavior is covered without shelling out in unit tests.
- Pytest retained report finalization accepts terminal reporter stats and uses them as the public
  count source when available, while preserving the previous in-memory fallback for direct unit use.

---

## Risks / Trade-offs

- Process pools can be slower for small target sets. Mitigation: changed-only and small runs stay
  serial, and worker counts are capped by target count.
- Fork-based parallelism is not universal. Mitigation: the runtime checks start-method support and
  falls back to serial execution when fork is unavailable.
- Content prefilters can create false negatives if triggers are incomplete. Mitigation: trigger
  tokens are deliberately broader than the final regex rules and focused tests cover governed
  command-literal behavior.
- Inlined hook bootstrap repeats a small code block. Mitigation: this is intentional because it
  keeps each extensionless hook entrypoint self-contained and avoids another public facade.

---

## Migration Plan

- Land runtime optimizations for strict mdformat, module layout, command literals, and import style.
- Land hook bootstrap hardening and remove the public hook-loading function.
- Land IDE sync Git-index refresh and pytest retained-count fixes with unit tests.
- Run focused unit tests and changed/full governance profiles, including CLI smoke no-cache coverage
  for the dynamic worker default.
- Inspect timing reports for remaining hotspots after this batch.

---

## Open Questions

- None.
