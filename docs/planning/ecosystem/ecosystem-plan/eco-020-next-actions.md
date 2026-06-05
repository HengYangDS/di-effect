---
Status: stable
Date: 2026-04-14
---

# Next Actions

- **Status**: Archived
- **Last Updated**: 2026-04-14
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

> **Section Goal**: Identify remaining delivery gaps after core completion.

- Track progress in [Architecture Map and Progress Ledger][ref-1] and keep it aligned with
  00_02/00_03.
- Publish packages (v0.3.0 artifacts pending).
- Publish extension compatibility matrix and support policy.
- Enforce assembly dependency contracts (automated gate against this plan).
- Deepen compile/cache profiling for hot paths and lock-free read paths.
- Normalize observability semantics across tiers (labels, metrics, trace fields).
- Remove remaining conda-specific residue from docs, checks, and bootstrap flows now that `pixi` is
  the authoritative host-env substrate; keep `mise` and `.envrc` projection-only unless the kernel
  explicitly changes.
- Expand migration/enterprise guidance with concrete roll-out templates.
- Maintain data-platform Stage 1 evidence (multi-source fusion + CDC/PIT PoCs) with smoke tests and
  Allure metadata.

[ref-1]: ../../archive/eco-004-architecture-map-and-progress-ledger.md
