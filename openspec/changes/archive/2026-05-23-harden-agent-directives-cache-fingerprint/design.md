# Design: Harden Agent Directives Cache Fingerprint

---

## Context

The policy runner already has a preflight binding for `Check agent directives`, and the CLI already
persists a fingerprint-backed cache entry. The failure mode is below that mechanism: the fingerprint
uses filesystem stat tokens for directory paths that can be mutated by Python runtime caches.

---

## Goals / Non-Goals

**Goals:**

- Make `agent-directives` cache validity depend on governed directive inputs, not runtime cache
  artifacts.
- Keep fingerprint labels repository-relative so identical task and primary worktrees agree.
- Preserve invalidation for changed directive JSON, rules projection, command registry files,
  governed import-scan Python sources, and restored deleted paths.

**Non-Goals:**

- Replacing the shared fingerprint cache lifecycle.
- Changing directive governance policy semantics.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/specs/proof-baseline/spec.md`

- Repo-local extensions retained:

  - The repo-local `di-effect policy run --profile full-cached` preflight cache mechanism.
  - The package-owned `agent-directives` fingerprint authority.

- Rejected parallel workflow:

  - A new cache profile or second directive cache file would hide the boundary error instead of
    fixing the authoritative fingerprint.

---

## Decisions

- Use repository-relative file content tokens for concrete governed files, because content is the
  semantic input and path labels must survive linked worktree execution.
- Use directory existence tokens only for required directive roots, not directory mtimes, because
  mtime is an incidental filesystem signal.
- Track deleted-path restoration by adding the exact deleted path as an optional input, because the
  policy only needs to know whether that governed path reappears.
- Exclude `__pycache__`, `.mypy_cache`, `.pytest_cache`, and `.ruff_cache` from Python source scans,
  because those are runtime artifacts rather than directive inputs.

---

## Risks / Trade-offs

- First run after the change may miss old cache entries: acceptable, because the next clean run
  writes the new authoritative fingerprint.
- Content hashing costs more per file than stat reads: acceptable for this narrow governance scan,
  and it avoids repeated process execution caused by false misses.

---

## Migration Plan

- Land the fingerprint change and focused regression tests.
- Validate direct CLI cache hit behavior and policy preflight behavior.
- Archive the OpenSpec change after live spec synchronization.

---

## Open Questions

- None.
