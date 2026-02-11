# 11 Ops Serving and Quality: Service Interfaces

## 11.9 Service Interface Design

### 11.9.1 JDBC query service

- Read-only accounts and views.
- Enforced query timeouts and concurrency caps.

### 11.9.2 REST/HTTP query service

- Standard query endpoints with versioned paths.
- Returns standardized JSON/CSV.

### 11.9.3 Streaming subscription service

- Topic-based subscriptions (tick/bar/factor).
- Incremental pushes; avoid full scans.

### 11.9.4 Contract examples

- See 12.4 for REST/JDBC/stream contract examples.
