# 05 Implementation Core: Risk and Migration

## 5.5 Risk Register and Mitigations

### Technical risks

- Poor partitioning leads to query degradation.
- Mixed batch and streaming contend for resources.
- Compatibility upgrades introduce semantic drift.

### Operational risks

- License constraints block required features.
- Plugin/SDK versions drift.
- Single configuration changes trigger instability.

### Mitigations

- Partition reviews with baseline benchmarks.
- Batch/stream isolation and quota enforcement.
- Pre-upgrade regression and staged rollout.

## 5.6 Migration and Cutover Strategy

### Dual-write phase

- Dual-write to legacy and DolphinDB.
- Consistency reconciliation.

### Gradual cutover

- Switch lower-risk workloads first.
- Cut core paths after stability.

### Rollback strategy

- Roll back within compatibility constraints.
- Use replay to repair data if needed.
