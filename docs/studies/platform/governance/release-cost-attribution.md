---
Status: stable
Date: 2026-04-14
---

# Performance and Cost: Cost Attribution

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-04.03 Cost Attribution and Usage Metrics

Goal: make cost and value measurable.

Key fields:

- `ownership.team`, `cost.center`, `dataset.tier`.
- Usage metrics: `query_count`, `bytes_read`, `cpu_seconds`.

Simple cost formula:

- `cost = storage_gb * unit_price + cpu_seconds * unit_price + bytes_read * unit_price`.

Use cases:

- Detect high-cost/low-value datasets and trigger downgrade or archive.
- Provide evidence for capacity and budget planning.