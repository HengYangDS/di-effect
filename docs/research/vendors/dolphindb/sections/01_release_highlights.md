# 01 Overview and Fit: Release Highlights

## 1.5 Release Notes Highlights (Baseline: see 1.9)

### 1.5.1 New features

- MCP Server support (including Dify integration and clustered deployment).
- HTTP SSO support with `oauthAllowPasswordLoginNodes`.
- Low-latency engine license control.
- New functions: `attributeTypes`, `histogram`, and related helpers.
- Expanded FICC pricing and curve construction functions.

### 1.5.2 Improvements

- `subscribeTable` thread allocation tuning.
- `createCrossSectionalEngine` supports columnar tuples.
- Orca stream table permissions and cross-cluster subscription enhancements.
- Partition pruning and TIMESTAMP partition query optimizations.

### 1.5.3 Fixes

- Reactive State Engine low-latency write crash.
- TSDB crash when `sortKey` is SYMBOL.
- Streaming SQL camelCase parsing error.
- WebSocket subscription pushing empty results.

### 1.5.4 Recent milestones (Baseline stream)

- See 1.9 for baseline milestone versions.
- Track milestone deltas in the baseline change log.
