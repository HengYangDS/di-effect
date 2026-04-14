---
Status: stable
Date: 2026-04-14
---

# Implementation Delivery Readiness: Canary and Rollback

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-06.07 Canary and Rollback Playbook

### DDB-06.07.01 Canary strategy

- Cut low-frequency data and non-core strategies first.
- Expand after stability proof.

### DDB-06.07.02 Rollback strategy

- Roll back within compatibility constraints.
- Keep a dual-write window for safety.