# Evolution Path - From Data Platform to Multi-Scenario Fabric

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

> **Goal**: Show how the platform evolves without rewriting the kernel.

Phases (top-down):

1. **Kernel stabilization**: DI-Effect core + policy registry are stable and audited.
1. **Data platform baseline**: ingestion + PIT/CDC + quality + deterministic export.
1. **Governance hardening**: lineage, catalog, and audit sink in strict mode.
1. **Scenario expansion**: ML, BI, AI, and research layers adopt the same spec + policy contracts.
1. **Fabric convergence**: cross-domain workflows (features -> strategies -> BI) share lineage and
   policy gates.

Notes:

- This is additive: each phase builds on the previous without changing core semantics.
- The quant platform roadmap below is the concrete instantiation of phase 2+.
