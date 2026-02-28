# 1. Automated Regression and Replay Testing

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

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

- Replay configs use policy registry (`di_effect_data/policy/registry.toml`) keys (SSOT); Appendix A
  is the documentation mirror (see
  [02_APPENDIX_A_POLICY_DSL_METADATA_KEYS.md](../../../../90_APPENDIX/02_APPENDIX_A_POLICY_DSL_METADATA_KEYS.md)).

Required artifacts:

- replay config (window + params)
- expected metrics (`quality.pass`, `data.volume.rows`)
- diff report stored in audit sink

Notes:

- If replay diff exceeds threshold, block promotion.
- Always include `release.version` plus the script registry hash (`script.hash`) when available.
