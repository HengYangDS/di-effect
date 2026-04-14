---
Status: stable
Date: 2026-04-14
---

# Architecture and Models: Performance and Security

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


## DDB-03.04 Performance, Capacity, and Reliability Strategy

- Partition pruning is the primary optimization target.
- Isolate streaming from batch to reduce interference.
- Use compute nodes for high concurrency and streaming.
- Observe: ingest throughput, query P50/P95/P99, end-to-end lag, backlog, and resource usage.
- Reliability: partition-level backups + metadata protection + replay as recovery path.
- **Last Updated**: 2026-02-20

---

## DDB-03.05 Security and Governance

- OAuth SSO for unified authentication.
- Role-based permissions and least privilege.
- Isolate batch and interactive workloads to avoid privilege leakage.
- Audit critical data changes.