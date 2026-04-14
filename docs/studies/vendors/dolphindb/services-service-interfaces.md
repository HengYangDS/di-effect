---
Status: stable
Date: 2026-04-14
---

# Ops Serving and Quality: Service Interfaces

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-11.09 Service Interface Design

### DDB-11.09.01 JDBC query service

- Read-only accounts and views.
- Enforced query timeouts and concurrency caps.

### DDB-11.09.02 REST/HTTP query service

- Standard query endpoints with versioned paths.
- Returns standardized JSON/CSV.

### DDB-11.09.03 Streaming subscription service

- Topic-based subscriptions (tick/bar/factor).
- Incremental pushes; avoid full scans.

### DDB-11.09.04 Contract examples

- REST/JDBC/stream contract examples: DDB-12.04 in
  [monitoring-interface-contracts.md](monitoring-interface-contracts.md).