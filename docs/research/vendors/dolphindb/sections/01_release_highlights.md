# 01 Overview and Fit: Release Highlights

## DDB-01.05 Release Notes Highlights (Baseline: see DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`)

### DDB-01.05.01 New features

- MCP Server support (including Dify integration and clustered deployment).
- HTTP SSO support with `oauthAllowPasswordLoginNodes`.
- Low-latency engine license control.
- New functions: `attributeTypes`, `histogram`, and related helpers.
- Expanded FICC pricing and curve construction functions.

### DDB-01.05.02 Improvements

- `subscribeTable` thread allocation tuning.
- `createCrossSectionalEngine` supports columnar tuples.
- Orca stream table permissions and cross-cluster subscription enhancements.
- Partition pruning and TIMESTAMP partition query optimizations.

### DDB-01.05.03 Fixes

- Reactive State Engine low-latency write crash.
- TSDB crash when `sortKey` is SYMBOL.
- Streaming SQL camelCase parsing error.
- WebSocket subscription pushing empty results.

### DDB-01.05.04 Recent milestones (Baseline stream)

- See DDB-01.09 (`docs/research/vendors/dolphindb/sections/01_version_facts.md`) for baseline milestone versions.
- Track milestone deltas in the baseline change log.
