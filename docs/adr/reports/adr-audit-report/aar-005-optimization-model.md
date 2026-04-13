# ADR Audit Report: Optimization Model

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

Objective: maximize long-term enterprise value under strict constraints: correctness, explicit
boundaries, testability, minimal app surface, readability, maintainability, flexibility,
extensibility, Python 3.6-3.13 compatibility, minimal core dependencies. Integration readiness
across mainstream Python and data/infra stacks is achieved via adapters, not core coupling. The
optimum is the smallest core that preserves semantic rigor and performance while enabling unlimited
growth through extensions.

Success means a stable core that is complete within its semantic boundary, with minimal surface
area, a minimal app-facing workflow, and an extension system that scales without architectural
drift.

______________________________________________________________________

## Balance Rules - Trade-off Ladder

| Tension                             | Balance rule                                                                                       | Outcome                          |
| ----------------------------------- | -------------------------------------------------------------------------------------------------- | -------------------------------- |
| Minimal core vs integration breadth | Keep contracts in core; integrations in extensions                                                 | Core stays small and stable      |
| Completeness vs minimalism          | Keep core complete within its semantic boundary; breadth stays in extensions                       | No core gaps or dependency bloat |
| Performance vs clarity              | Optimize only after profiling; keep hot paths lean                                                 | Zero-overhead fast path          |
| Type safety vs dynamic composition  | Explicit DepKey wrappers; allow type shorthand at API boundaries; no implicit type/name conversion | Predictable behavior             |
| Compatibility vs innovation         | Compat package for stable imports; extensions for new features                                     | Safe evolution                   |
| Observability vs overhead           | Hooks in core; exporters in extensions                                                             | Observability without core bloat |
| Reuse vs reinvention                | Prefer mature packages; avoid bespoke core frameworks                                              | Lower risk and higher quality    |
| Governance vs velocity              | Encode governance in metadata + CI profiles; runtime warns and preserves unknown keys              | Compliance without blocking      |
