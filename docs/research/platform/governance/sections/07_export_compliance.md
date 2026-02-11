# 07 Quality and Reliability: Export Compliance

## 7.5 Data Export and Sharing Compliance Gateway

Controls:

- Export levels by `governance.classification`.
- External sharing requires approval and masking.
- Exports log `export_event` and `result_uri`.

Export event (JSON):

```json
{
  "event_type": "data_export",
  "dataset_id": "ds://fundamental/finance_quarterly",
  "owner": "team:data",
  "classification": "confidential",
  "mask_policy": "v2.1",
  "approved_by": "owner:security",
  "result_uri": "oss://export/finance_20260210",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Exports must be traceable to approvals and policy versions.
- Attach read-only snapshots and checksums where possible.
- Security baseline automation for exports lives in 9.6.
