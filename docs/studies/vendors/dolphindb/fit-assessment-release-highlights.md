---
Status: stable
Date: 2026-04-14
---

# Overview and Fit: Release Highlights

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## DDB-01.05 Release Notes Highlights (Baseline: per DDB-01.09 in [fit-assessment-version-facts.md](./fit-assessment-version-facts.md))

### DDB-01.05.01 New features

- MCP Server support, including Dify integration and cluster mode deployment.
- `oauthAllowPasswordLoginNodes` for scoped username-password authentication.
- HTTP protocol support in SSO.
- License control for the low-latency engine.
- New analytics and fixed income functions: `attributeTypes`, `histogram`,
  `bondInstrumentCalculator`, `bondYieldCurveBuilder`, and interest rate curve and FX surface
  builders.
- MCP tool and prompt management functions plus new permissions (MCP_MANAGE, MCP_DEVELOP, MCP_EXEC).

### DDB-01.05.02 Improvements

- Optimized `subscribeTable` thread allocation when hash is not specified.
- `getStreamingStat` now returns workerId even when no data is consumed.
- SSO improvements: fixed default port issues and enhanced oauthUserField parsing for nested JSON.
- `createCrossSectionalEngine` supports processing columnar tuples.

### DDB-01.05.03 Fixes

- Reactive state engine crash during low-latency writes.
- TSDB crash when `sortKey` is SYMBOL.
- WebSocket subscriptions pushing empty results.
- Checkpoint deserialization failures after upgrading from 3.00.0.x to 3.00.2.x into 3.00.4.x.
- `registerStreamingSQL` failing to parse camelCase field names.

### DDB-01.05.04 Recent milestones (Baseline stream)

- Baseline milestone versions: DDB-01.09 in
  [fit-assessment-version-facts.md](./fit-assessment-version-facts.md).
- Track milestone deltas in the baseline change log.
- Release note sources: DDB-90.01.05 in [references-readme.md](./references-readme.md).