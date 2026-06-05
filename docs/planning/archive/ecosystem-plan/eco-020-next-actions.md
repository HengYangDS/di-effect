---
Status: stable
Date: 2026-06-06
---

# Next Actions

- **Status**: Archived
- **Last Updated**: 2026-06-06
- **Snapshot Date**: 2026-04-14
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../eco-001-ecosystem-plan.md)

> **Section Goal**: Identify remaining delivery gaps after core completion.

## Archive Notice

The bullets below are historical backlog evidence from the archived ecosystem plan. Do not treat
them as current release or implementation tasks. Current release status lives in
[Release Operations](../../../operations/release/README.md) and [CHANGELOG](../../../../CHANGELOG.md).

- Track progress in [Architecture Map and Progress Ledger][ref-1] and keep it aligned with
  00_02/00_03.
- Historical snapshot: publish packages (v0.3.0 artifacts were pending when this record was
  captured).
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

[ref-1]: ../eco-004-architecture-map-and-progress-ledger.md
