---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Next Step Plan - Sustainment and Expansion

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

---

## Phase 0: SSOT continuity

- Snapshot ADR set before further edits.
- Keep [ADR Index](../../adr-index.md) and
  [ADR: Dependency Map - di-effect-core](../../adr-dependency-map.md) aligned with accepted ADRs.
- Keep data-platform guides aligned with ADR-034/ADR-035 and Policy DSL - Metadata Keys.
- Keep app-layer minimization patterns aligned with [Enterprise Positioning][ref-1] and
  [Code Examples](../../../guides/usage/code-examples.md).

### Phase 1: Policy registry sustainment

- Maintain [`di_effect_data/pkgdata/policy/registry.toml`][ref-2] as the key-level SSOT for
  metadata.
- Regenerate Policy DSL - Metadata Keys from the registry and keep optional JSON export generation.
- Keep policy registry lint and export validation wired into extension CI.

### Phase 2: Ecosystem delivery (per ecosystem plan)

- Implement Tier 3/4/5 adapters and integrations
  (surface/adapters/orchestration/distributed/dataframe/governance).
- Add parity suites per orchestrator beyond the baseline adapter.

### Phase 3: Long-horizon quality

- Maintain performance checks and law checks.
- Preserve Python 3.6-3.13 compatibility and keep coverage/quality gates green.

[ref-1]: ../../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
[ref-2]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
