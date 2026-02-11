# 09 Observability and Contracts: Caching and Security

## 9.5 Data Service Caching and Nearline Compute

Goal: offload hot queries from realtime paths.

Cache layers:

- L1 hot cache: in-memory tables or local compute.
- L2 nearline cache: materialized views or pre-aggregates.
- L3 cold cache: parquet/object storage.

Cache strategy (example):

| Dataset | cache_ttl_s | cache_key | Invalidation |
| --- | --- | --- | --- |
| minute_rt | 60 | date+sym | periodic refresh |
| snapshot_rt | 5 | sym | write-triggered |
| factor_daily | 3600 | date+sym | batch refresh |

Notes:

- Cache policy belongs in data product contracts.
- Cache hit rate and SLA feed KPIs.

## 9.6 Security Baseline and Audit Automation

Security baseline:

- SSO + MFA enforced.
- least privilege with role tiers.
- TLS and encrypted storage.
- key rotation and cert expiry alerts.

Audit automation:

- Daily export of `access_grant/access_revoke` summaries.
- High-privilege changes require secondary approval.
- External exports must log `export_event`.

Checklist:

| Check | Cadence | Action |
| --- | --- | --- |
| privileged role changes | daily | approval review |
| stale permissions | weekly | auto revoke |
| external exports | daily | audit archive |

Notes:

- Security baseline maps to `governance.classification`.
- Audit scripts integrate with orchestration and gates.
