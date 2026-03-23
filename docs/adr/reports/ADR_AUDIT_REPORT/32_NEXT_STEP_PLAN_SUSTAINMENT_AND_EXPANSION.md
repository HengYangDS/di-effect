# ADR Audit Report: Next Step Plan - Sustainment and Expansion

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../ADR_INDEX.md)

## Phase 0: SSOT continuity

- Snapshot ADR set before further edits.
- Keep `ADR_INDEX.md` and `ADR_DEPENDENCY_MAP.md` aligned with accepted ADRs.
- Keep data-platform guides aligned with ADR-034/ADR-035 and Policy DSL - Metadata Keys.
- Keep app-layer minimization patterns aligned with `guides/usage/03_ENTERPRISE_POSITIONING.md` and
  `guides/usage/01_CODE_EXAMPLES.md`.

### Phase 1: Policy registry sustainment

- Maintain `di_effect_data/pkgdata/policy/registry.toml` as the key-level SSOT for metadata.
- Regenerate Policy DSL - Metadata Keys from the registry and keep optional JSON export generation.
- Keep policy registry lint and export validation wired into extension CI.

### Phase 2: Ecosystem delivery (per ecosystem plan)

- Implement Tier 3/4/5 adapters and integrations
  (web/db/cloud/stream/distributed/dataframe/governance).
- Add parity suites per orchestrator beyond the baseline adapter.

### Phase 3: Long-horizon quality

- Maintain performance checks and law checks.
- Preserve Python 3.6-3.13 compatibility and keep coverage/quality gates green.
