# 01 Data Products and Examples: Data Map Entity

## 1.3 Data Map Entity Example (JSON)

```json
{
  "dataset_id": "ds://market/minute_rt",
  "name": "minute_rt",
  "tier": "gold",
  "owner": "data-platform",
  "source": ["mdl", "ftp"],
  "schema": {"name": "minute_rt_v1", "version": "1.0.0"},
  "partition": {"type": "date+sym"},
  "sla": {"freshness_s": "l1_baseline_s", "publish_s": "l1_baseline_s"},
  "lifecycle": {"retention_days": 30, "archive_uri": "oss://cold/market/minute"},
  "lineage": {"inputs": ["ds://market/tick_rt"], "outputs": ["ds://factor/alpha_base"]},
  "health": {"score": 95, "status": "green", "e2e_latency_ms_p99": "l1_baseline_ms"}
}
```

Notes:

- `health` is a data map extension, not a policy metadata key.
- `lineage.inputs/outputs` enable replay and audit.
- Resolve `l1_baseline_*` to the baselines in 6.7 (convert units as needed).
