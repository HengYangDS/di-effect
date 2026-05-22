# Design: Harden Policy Cache Hit Coverage

---

## Context

The full cached policy profile is slow because several Python quality steps can still spawn even
when the cache contains equivalent successful proof. The concrete gaps are target-shape gaps:
`pydoclint` directory inputs are not cacheable until expanded to files, and `mypy` no-target runs
delegate ownership to `[tool.mypy].files` without a cache key that represents that config-owned
scope.

---

## Goals / Non-Goals

**Goals:**

- Keep CLI runtimes as the target-resolution SSOT for their tools.
- Let policy preflight skip `pydoclint` and `mypy` only when it can prove the same cache key and
  fingerprint the CLI runtime would use.
- Prevent missing explicit target selectors from falling back to broad default cache hits.

**Non-Goals:**

- Do not replace canonical blocking proof tools.
- Do not weaken policy gates or add skip flags.
- Do not introduce a second cache framework.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Existing active change and delta-spec lifecycle under `openspec/changes/`.
  - Existing `proof-baseline` capability ownership for tests, lint, type checks, and proof gates.

- Repo-local extensions retained:

  - Repo-local policy preflight probes remain the process-startup optimization layer.
  - Tool-owned CLI runtimes remain the source of target resolution and fingerprint semantics.

- Rejected parallel workflow:

  - A separate policy-only target resolver was rejected because it would recreate the drift that
    caused the miss; preflight must reuse tool-owned semantics.

---

## Decisions

- `pydoclint` resolves default and explicit directory inputs to concrete Python files before scoped
  cache evaluation, so cache eligibility is based on the same file set that the tool will run.
- `mypy` full-config caching uses a single dedicated key for no-explicit-target runs and computes
  fingerprints from `[tool.mypy].files`; if that config scope does not resolve to concrete files,
  the cache path is disabled for that run.
- Policy preflight distinguishes "no explicit targets" from "explicit target selector failed" before
  checking cache entries. A missing `--targets-file` is therefore a cache miss, not permission to
  use a default or full-config cache hit.
- Full-config `mypy` fingerprinting is deferred until cache controls and context checks pass, so
  disabled cache runs do not pay a repository file-scan cost.

---

## Risks / Trade-offs

- More complete cache fingerprints may scan more files on a cold full-config `mypy` cache attempt.
  The scan happens only when cache is enabled and the interpreter context is cache-safe.
- Directory expansion changes pydoclint cache granularity from directory-shaped inputs to concrete
  file batches. This matches the existing scoped-cache contract and avoids directory timestamp
  ambiguity.

---

## Migration Plan

- Keep existing cache locations and versions.
- Add focused unit coverage for CLI cache saves, cache hits, preflight hits, and explicit selector
  misses.
- Validate with targeted tests, OpenSpec checks, fast policy, and hot full-cached policy runs.

---

## Open Questions

- None.
