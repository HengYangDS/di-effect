# 05 Isolation and Ops: Replay Orchestration

## 5.2 Replay/Patch/Revise Orchestration and Output Report

Job types:

| Type | Trigger | Goal | Pool |
| --- | --- | --- | --- |
| replay | historical recompute | batch replay consistency | batch |
| patch | late repair | L1/L2 correction | patch |
| revise | semantic revision | versioned outputs | batch |

Job fields:

- `run_id`, `dataset_id`, `window_start`, `window_end`.
- `job_type`, `priority`, `dry_run`, `approval_id`.
- `target_schema`, `target_version`, `result_uri`.

Output report (JSON):

```json
{
  "run_id": "replay_20260210_001",
  "dataset_id": "ds://market/minute_rt",
  "window": {"start": "2026-02-01", "end": "2026-02-07"},
  "rows_in": 120000000,
  "rows_out": 119998000,
  "pit_gap_count": 0,
  "quality_pass": true,
  "diff_count": 12,
  "checksum": "md5:xxxx",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Replay jobs must not consume L1 hot pools.
- Revision jobs keep prior versions with rollback windows.
