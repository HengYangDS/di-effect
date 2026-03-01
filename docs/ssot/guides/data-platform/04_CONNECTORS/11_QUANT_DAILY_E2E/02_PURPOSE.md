# Purpose

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Goal**: Validate a full quant daily ETL path with overwrite writes, CDC + PIT zipper merge,
> DolphinDB factor computation, and CSV export.

This E2E scenario uses A-share daily snapshots landing in MySQL, derives CDC events, merges into a
PIT zipper table, calculates a cross-sectional factor in DolphinDB, and exports the factor to CSV.
