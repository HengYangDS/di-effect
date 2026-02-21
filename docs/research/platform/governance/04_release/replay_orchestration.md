# 05 Isolation and Ops: Replay Orchestration

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-05.02 Replay/Patch/Revise Orchestration and Output Report

Job types:

| Type   | Trigger              | Goal                     | Pool  |
| ------ | -------------------- | ------------------------ | ----- |
| replay | historical recompute | batch replay consistency | batch |
| patch  | late repair          | L1/L2 correction         | patch |
| revise | semantic revision    | versioned outputs        | batch |

Job fields:

- `run_id`, `dataset_id`, `window_start`, `window_end`.
- `job_type`, `priority`, `dry_run`, `approval_id`.
- `target_schema`, `target_version`, `result_uri`.

Output report (JSON):

```json
{
  "run_id": "replay_YYYYMMDD_001",
  "dataset_id": "ds://market/minute_rt",
  "window": {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"},
  "rows_in": "rows_in_count",
  "rows_out": "rows_out_count",
  "pit_gap_count": "pit_gap_count",
  "quality_pass": true,
  "diff_count": "diff_count",
  "checksum": "md5:xxxx",
  "ts": "YYYY-MM-DDTHH:MM:SSZ"
}
```

Notes:

- Replay jobs must not consume L1 hot pools.
- Revision jobs keep prior versions with rollback windows.
