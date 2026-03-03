# Signals Registry and Naming - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Keep signals discoverable without mixing them with metadata keys.

Key takeaways:

- Metadata keys are validated by the policy registry (`di_effect_data/pkgdata/policy/registry.toml`);
  signals are emitted by hooks/adapters. Policy DSL - Metadata Keys in
  [Policy DSL - Metadata Keys](../90_APPENDIX/02_POLICY_DSL_METADATA_KEYS.md) is the documentation
  mirror.
- Signals should be stable, versioned by dashboards and runbooks, not by schema rules.
- A lightweight signal registry is recommended as documentation only (no runtime enforcement).

Signal families (minimal):

| Type    | Prefix       | Examples                                  | Owner      |
| ------- | ------------ | ----------------------------------------- | ---------- |
| Metrics | `pipeline.*` | `pipeline.run.count`, `step.duration_ms`  | platform   |
| Metrics | `data.*`     | `data.volume.rows`, `data.freshness.s`    | owners     |
| Metrics | `quality.*`  | `quality.pass`, `quality.fail.count`      | quality    |
| Events  | `lineage.*`  | `lineage.emitted`, `lineage.diffed`       | governance |
| Events  | `release.*`  | `release.promoted`, `release.rolled_back` | platform   |

Rules:

- Signals are not metadata keys; do not add them to the policy registry
  (`di_effect_data/pkgdata/policy/registry.toml`).
- Always include `release.version` and `run_id` when available.
- Keep signal names short and scoped to a clear owner.
