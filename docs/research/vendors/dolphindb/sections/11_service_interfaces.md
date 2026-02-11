# 11 Ops Serving and Quality: Service Interfaces

## 11.9 Service Interface Design

### JDBC query service

- Read-only accounts and views.
- Enforced query timeouts and concurrency caps.

### REST/HTTP query service

- Standard query endpoints with versioned paths.
- Returns standardized JSON/CSV.

### Streaming subscription service

- Topic-based subscriptions (tick/bar/factor).
- Incremental pushes; avoid full scans.
