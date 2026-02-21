# 06 Implementation Delivery Readiness: Canary and Rollback

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-06.07 Canary and Rollback Playbook

### DDB-06.07.01 Canary strategy

- Cut low-frequency data and non-core strategies first.
- Expand after stability proof.

### DDB-06.07.02 Rollback strategy

- Roll back within compatibility constraints.
- Keep a dual-write window for safety.
