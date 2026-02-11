# 12 Ops Tooling: Capacity Estimation

## DDB-12.06 Capacity Estimation Formula (Simple)

- Storage = daily rows * row size * retention days * replicas.
- Hot memory = hot partition size * access ratio.
- Compute = peak QPS * average cost / concurrency target.
