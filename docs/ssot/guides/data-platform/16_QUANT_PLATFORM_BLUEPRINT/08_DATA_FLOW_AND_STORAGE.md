# Data Flow and Storage

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../16_QUANT_PLATFORM_BLUEPRINT.md](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Align storage tiers and data flow with PIT and SLA.

Storage strategy:

- DolphinDB ODS and curated layers are the primary system of record.
- Cold storage uses object store and file storage; DolphinDB retains hot windows.
- Exports include NumPy memmap for research and strategy simulators.

Data flow:

1. Ingest raw (MySQL, FTP, object storage, API, intraday transfer).
2. Normalize schema and time fields; persist to ODS tables.
3. Merge CDC and snapshot to PIT zipper tables (L3 final).
4. Build curated views and derived datasets.
5. Export to consumers (API, memmap, BI, risk).

---
