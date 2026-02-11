# 05 Implementation Core: Risk and Migration

## 5.5 Risk Register and Mitigations

### 5.5.1 Technical risks

- Poor partitioning leads to query degradation.
- Mixed batch and streaming contend for resources.
- Compatibility upgrades introduce semantic drift.

### 5.5.2 Operational risks

- License constraints block required features.
- Plugin/SDK versions drift.
- Single configuration changes trigger instability.

### 5.5.3 Mitigations

- Partition reviews with baseline benchmarks.
- Batch/stream isolation and quota enforcement.
- Pre-upgrade regression and staged rollout.

## 5.6 Migration and Cutover Strategy

### 5.6.1 Dual-write phase

- Dual-write to legacy and DolphinDB.
- Consistency reconciliation.

### 5.6.2 Gradual cutover

- Switch lower-risk workloads first.
- Cut core paths after stability.

### 5.6.3 Rollback strategy

- Roll back within compatibility constraints.
- Use replay to repair data if needed.
