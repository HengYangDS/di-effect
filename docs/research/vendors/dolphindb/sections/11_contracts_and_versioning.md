# 11 Ops Serving and Quality: Contracts and Versioning

## 11.5 Data Product Contracts (API/Service)

### 11.5.1 Dataset contract fields

- `name`, `owner`, `schema_version`, `refresh_sla`, `quality_level`, `quality_rule_ids`.

### 11.5.2 Service contract example

```json
{
  "dataset": "md_clean_tick",
  "owner": "data-platform",
  "schema_version": "v1",
  "refresh_sla": "policy.sla.l1.baseline_s",
  "quality_level": "gold",
  "quality_rule_ids": ["Q-TS-001", "Q-PRICE-001"],
  "access": {
    "protocols": ["jdbc", "rest", "stream_sub"],
    "default_view": "md_clean_tick_v"
  }
}
```

### 11.5.3 Data service/API contract (compact)

```json
{
  "name": "market_minute_rt",
  "dataset_id": "ds://market/minute_rt",
  "schema_name": "minute_rt_v1",
  "owner": "data-platform",
  "tier": "gold",
  "sla_max_duration_s": "policy.sla.l1.baseline_s",
  "freshness_sla_s": "policy.sla.l1.baseline_s",
  "rate_limit_qps": "governance_6_2_default",
  "fields": ["ts", "sym", "open", "high", "low", "close", "vwap", "volume"],
  "quality_rule_ids": ["Q-TS-001"],
  "access": {
    "roles": ["role:trading", "role:risk"],
    "mask": []
  }
}
```

Notes:

- Align API contracts with `catalog.*` and `schema.*`.
- Resolve `policy.sla.l1.baseline_s` to the L1 baseline in 7.5 for gold tiers.
- Resolve `governance_6_2_default` to the rate limits in governance 6.2.
- Changes follow gates and rollback (see 10.3).

### 11.5.4 Versioning and deprecation

- Version API and dataset together; retain old version during transition.
- Major changes provide rollback windows and field alternatives.
- Sync version changes to data map and audit logs.
