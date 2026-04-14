---
Status: stable
Date: 2026-04-14
---

# Ops Tooling: Capacity Estimation

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-12.06 Capacity Estimation Formula (Simple)

- Storage = daily rows *row size* retention days * replicas.
- Hot memory = hot partition size * access ratio.
- Compute = peak QPS * average cost / concurrency target.