---
Status: stable
Date: 2026-04-14
---

# Data Products and Examples: Data Map Entity

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-01.03 Data Map Entity Example (JSON)

```json
{
  "dataset_id": "ds://market/minute_rt",
  "name": "minute_rt",
  "tier": "gold",
  "owner": "data-platform",
  "source": ["mdl", "ftp"],
  "schema": {"name": "minute_rt_v1", "version": "1.0.0"},
  "partition": {"type": "date+sym"},
  "sla": {"freshness_s": "policy.sla.l1.baseline_s", "publish_s": "policy.sla.l1.baseline_s"},
  "lifecycle": {"retention_days": 30, "archive_uri": "oss://cold/market/minute"},
  "lineage": {"inputs": ["ds://market/tick_rt"], "outputs": ["ds://factor/alpha_base"]},
  "health": {"score": 95, "status": "green", "e2e_latency_ms_p99": "policy.sla.l1.baseline_ms"}
}
```

Notes:

- `health` is a data map extension, not a policy metadata key.
- `lineage.inputs/outputs` enable replay and audit.
- Resolve `policy.sla.l1.baseline_*` to the baselines per GOV-06.07 in
  [sla-sla-baselines.md](./sla-sla-baselines.md) (convert units under the relevant scope).
