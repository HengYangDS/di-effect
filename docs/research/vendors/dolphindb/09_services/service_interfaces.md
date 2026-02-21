# 11 Ops Serving and Quality: Service Interfaces

- **Last Updated**: 2026-02-20

______________________________________________________________________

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

- REST/JDBC/stream contract examples: DDB-12.04 in `docs/research/vendors/dolphindb/sections/12_interface_contracts.md`.
