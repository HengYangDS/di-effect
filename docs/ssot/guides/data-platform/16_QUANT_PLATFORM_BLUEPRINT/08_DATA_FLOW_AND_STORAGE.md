# Data Flow and Storage

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Align storage tiers and data flow with PIT and SLA.

Storage strategy:

- DolphinDB ODS and curated layers are the primary system of record.
- Cold storage uses object store and file storage; DolphinDB retains hot windows.
- Exports include NumPy memmap for research and strategy simulators.

Data flow:

1. Ingest raw (MySQL, FTP, object storage, API, intraday transfer).
1. Normalize schema and time fields; persist to ODS tables.
1. Merge CDC and snapshot to PIT zipper tables (L3 final).
1. Build curated views and derived datasets.
1. Export to consumers (API, memmap, BI, risk).
