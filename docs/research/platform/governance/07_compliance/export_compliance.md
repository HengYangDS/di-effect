# 07 Quality and Reliability: Export Compliance

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-07.05 Data Export and Sharing Compliance Gateway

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
  "mask_policy": "policy_version_id",
  "approved_by": "owner:security",
  "result_uri": "oss://export/finance_YYYYMMDD",
  "ts": "YYYY-MM-DDTHH:MM:SSZ"
}
```

Notes:

- Exports must be traceable to approvals and policy versions.
- Attach read-only snapshots and checksums where possible.
- Security baseline automation for exports lives per GOV-09.06 in `docs/research/platform/governance/sections/09_security_baseline.md`.
