# ADR Audit Report: Archive ADR Delta Analysis (Historical Inputs)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

Historical ADR documents are non-SSOT and include pre-final assumptions. Only items that strengthen
current boundaries or fill gaps are adopted.

| Archive signal                                                                                                              | Current ADR coverage                                             | Decision / Action                                                                                                                                                               |
| --------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dependency capability reuse (attrs, pyrsistent, immutables, lazy-object-proxy, wrapt/makefun, pluggy, networkx, cachetools) | ADR-001, ADR-006, ADR-027, ADR-018, ADR-029, ADR-016 + core docs | Retain as implementation guidance; keep compat boundary and optional extras; no new ADR required.                                                                               |
| Immutables hot-path optimization (Registry/Cache)                                                                           | ADR-029 + core docs (map backend)                                | Treat immutables as an optional MapBackend for hot paths; keep pyrsistent default for portability; gate by performance evidence.                                                |
| makefun + hypothesis "mandatory"                                                                                            | ADR-006, ADR-020, ADR-025 + test docs                            | makefun remains core dependency when constructor injection requires signature preservation; hypothesis remains test-only but required in di-effect-test; no runtime dependency. |
| Deep observability integration (structlog/OTel in core)                                                                     | ADR-011, ADR-015                                                 | Keep exporters and SDKs in extensions; core emits data-only hooks only.                                                                                                         |
| Retry/resilience in core (tenacity)                                                                                         | ADR-020, ADR-025                                                 | Keep resilience helpers in extensions or stdlib; do not add to core runtime.                                                                                                    |
| Property-based laws (hypothesis)                                                                                            | Guidelines + CI gates                                            | Keep as test requirement in di-effect-test; no runtime dependency in core.                                                                                                      |
| Early rejection of five-layer architecture                                                                                  | ADR-002                                                          | Superseded by accepted five-layer core; no change.                                                                                                                              |
| Toolz/funcy FP utilities as core requirements                                                                               | ADR-020, ADR-025                                                 | Keep optional or stdlib-level; core stays minimal.                                                                                                                              |
| Prior assumption: no compatibility or breaking-change cost                                                                  | ADR-020, ADR-032                                                 | Superseded; compatibility boundaries and migration policy are now required.                                                                                                     |
| Prior simplification (Result + Computation only)                                                                            | ADR-003, ADR-023                                                 | Superseded; Effect remains core; FP adapters stay in extensions.                                                                                                                |

______________________________________________________________________

## Archive Delta Rationale Appendix

Rationale highlights for each historical signal:

- Dependency capability reuse: Adopted as implementation guidance only. The behavior is already
  governed by ADR-020 (reuse policy), ADR-029 (MapBackend), ADR-006 (constructor injection signature
  integrity), and ADR-027 (hooks). No new ADR needed.
- Immutables hot-path optimization: Adopted as an optional MapBackend for hot paths; pyrsistent
  remains the default for portability. Promotion to default requires performance evidence.
- makefun + hypothesis: makefun is retained where constructor injection requires signature
  preservation; hypothesis is required in di-effect-test but remains test-only (no runtime
  dependency).
- Observability in core: Rejected for core; keep as extension-only per ADR-011/ADR-015 to avoid core
  bloat and preserve data-only diagnostics.
- Retry/resilience in core: Rejected for core; belongs in extensions or stdlib to keep Injector
  semantics deterministic (ADR-020/ADR-025).
- Property-based law testing: Adopted in tests (di-effect-test) to enforce Result/Effect laws; not a
  runtime dependency (guidelines + CI gates).
- Five-layer architecture rejection: Superseded by ADR-002; core stays five-layer as the sole
  runtime engine.
- Toolz/funcy as core requirements: Not required for core; remain optional or stdlib-level
  (ADR-020/ADR-025).
- No compatibility cost assumption: Superseded by ADR-032 and migration policy; breaking changes
  require explicit guidance.
- Result+Computation only: Superseded by ADR-003/ADR-023; Effect remains core; FP adapters in
  extensions.
