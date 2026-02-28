# Optimal Balance - Under Constraints

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

| Tension                         | Decision                                          | Rationale                              |
| ------------------------------- | ------------------------------------------------- | -------------------------------------- |
| Core stability vs features      | Keep core minimal; add integrations in extensions | Stable kernel and long-term evolution  |
| DSL brevity vs clarity          | Small builder, explicit names                     | Readable and audit-friendly            |
| Type safety vs flexibility      | Typed config + DI overrides                       | Safe defaults with escape hatches      |
| Performance vs abstraction      | Compiled plans + caching                          | Low overhead and predictable latency   |
| Integration breadth vs coupling | Adapter per domain                                | Decoupled upgrades and minimal lock-in |
| Governance vs velocity          | Policy metadata + gated promotion                 | Compliance without blocking iteration  |
