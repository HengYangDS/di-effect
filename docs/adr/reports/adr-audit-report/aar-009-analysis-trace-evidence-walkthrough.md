---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Analysis Trace - Evidence Walkthrough

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

1. Apply [Guidelines: Quick Reference (Docs Mirror)][ref-1] as the top-level constraint system
   (SSOT/MECE/DRY, minimal core, Rule of Three).
1. Cross-check all ADRs for SSOT ownership and overlap, then validate against core docs and the
   ecosystem plan.
1. Inspect Field implementation modules (`core.py`, `observe.py`, `scope.py`, `path.py`, `cache.py`,
   `safe.py`, `fluid.py`, `free.py`) to classify capabilities into core, extensions, or reject.
1. Validate data-platform DSL/orchestration guides
   ([`README.md`](../../../guides/data-platform/README.md), [`data-platform-overview.md`][ref-2],
   [`dsl.md`](../../../guides/data-platform/dsl.md),
   [`adapters.md`](../../../guides/data-platform/adapters.md),
   [`appendix.md`](../../../guides/data-platform/appendix.md)) against ADR-034/ADR-035 and policy
   registry SSOT.
1. Review archived ADRs and dependency capability analyses for missing or conflicting decisions;
   adopt only those consistent with current boundaries.

[ref-1]: ../../../../rules/guidelines/quick_reference.md
[ref-2]: ../../../guides/data-platform/data-platform-overview.md
