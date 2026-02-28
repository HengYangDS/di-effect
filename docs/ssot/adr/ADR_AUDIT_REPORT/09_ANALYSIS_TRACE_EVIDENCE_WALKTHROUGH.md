# Analysis Trace - Evidence Walkthrough

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR_AUDIT_REPORT.md](../ADR_AUDIT_REPORT.md)

1. Apply [`rules/guidelines/quick_reference.md`](../../rules/guidelines/quick_reference.md) as the
   top-level constraint system (SSOT/MECE/DRY, minimal core, Rule of Three).
2. Cross-check all ADRs for SSOT ownership and overlap, then validate against core docs and the
   ecosystem plan.
3. Inspect Field implementation modules (`core.py`, `observe.py`, `scope.py`, `path.py`, `cache.py`,
   `safe.py`, `fluid.py`, `free.py`) to classify capabilities into core, extensions, or reject.
4. Validate data-platform DSL/orchestration guides (README.md, 00_INTRO/02_OVERVIEW.md, 01_DSL.md,
   03_ADAPTERS.md, 90_APPENDIX.md) against ADR-034/ADR-035 and policy registry SSOT.
5. Review archived ADRs and dependency capability analyses for missing or conflicting decisions;
   adopt only those consistent with current boundaries.

---
