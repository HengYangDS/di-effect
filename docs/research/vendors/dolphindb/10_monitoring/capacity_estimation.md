# 12 Ops Tooling: Capacity Estimation

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-12.06 Capacity Estimation Formula (Simple)

- Storage = daily rows * row size * retention days * replicas.
- Hot memory = hot partition size * access ratio.
- Compute = peak QPS * average cost / concurrency target.
