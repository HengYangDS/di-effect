---
Status: stable
Date: 2026-04-14
---

# Next Actions

- **Status**: Active
- **Last Updated**: 2026-04-13
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../eco-001-ecosystem-plan.md)

> **Section Goal**: Identify remaining delivery gaps after core completion.

- Track progress in [Architecture Map and Progress Ledger](../eco-004-architecture-map-and-progress-ledger.md) and keep it
  aligned with 00_02/00_03.
- Publish packages (v0.3.0 artifacts pending).
- Publish extension compatibility matrix and support policy.
- Enforce assembly dependency contracts (automated gate against this plan).
- Deepen compile/cache profiling for hot paths and lock-free read paths.
- Normalize observability semantics across tiers (labels, metrics, trace fields).
- Prove or reject `pixi` as the authoritative environment replacement candidate; keep `mise` and
  `.envrc` projection-only unless that proof explicitly changes the kernel. Run the pilot against
  the new proof-backed host-env contract, not against the retired implicit `environment.yml`
  dependency preload.
- Expand migration/enterprise guidance with concrete roll-out templates.
- Maintain data-platform Stage 1 evidence (multi-source fusion + CDC/PIT PoCs) with smoke tests and
  Allure metadata.
