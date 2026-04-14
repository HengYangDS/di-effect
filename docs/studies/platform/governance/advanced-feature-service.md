---
Status: stable
Date: 2026-04-14
---

# Metadata and Runbooks: Feature Service Consistency

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-03.08 Feature Service and Online/Offline Consistency

Goal: use the same feature logic for research and online inference.

Suggested structures:

- `feature_registry`(feature_id, expr, window, version, owner, ttl)
- `feature_offline` (batch results, PIT replay)
- `feature_online` (streaming results, low latency)

Consistency principles:

- Reuse the same UDF/script logic.
- Use `as_of_time` + `valid_from/valid_to` to align history and real time.
- Bind `feature_version` to `schema.version` for reproducible backtests.