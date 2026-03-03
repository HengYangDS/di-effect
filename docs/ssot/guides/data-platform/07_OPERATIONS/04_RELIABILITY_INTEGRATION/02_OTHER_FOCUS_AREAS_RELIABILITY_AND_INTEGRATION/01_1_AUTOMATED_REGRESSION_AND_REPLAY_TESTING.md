# Automated Regression and Replay Testing

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Catch regressions before production runs.

| Test type      | Scope             | Trigger      | Output      |
| -------------- | ----------------- | ------------ | ----------- |
| Contract tests | schema + checks   | PR / release | pass/fail   |
| Replay tests   | `backfill.window` | nightly      | diff report |
| Lineage diff   | inputs/outputs    | release      | graph diff  |

Notes:

- Replays must pin `release.version`.
- Use deterministic seeds and fixed windows.

Replay testing profile:

| Profile | Window      | Scope | Output            |
| ------- | ----------- | ----- | ----------------- |
| Nightly | 24 hours    | full  | diff report       |
| Release | full window | full  | acceptance report |

Notes:

- Replay configs use policy registry (`di_effect_data/pkgdata/policy/registry.toml`) keys (SSOT); Policy
  DSL - Metadata Keys is the documentation mirror (see
  [Policy DSL - Metadata Keys](../../../90_APPENDIX/02_POLICY_DSL_METADATA_KEYS.md)).

Required artifacts:

- replay config (window + params)
- expected metrics (`quality.pass`, `data.volume.rows`)
- diff report stored in audit sink

Notes:

- If replay diff exceeds threshold, block promotion.
- Always include `release.version` plus the script registry hash (`script.hash`) when available.
