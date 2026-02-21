# 02 Access and Standards: Naming and Versioning

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-02.05 Asset Naming and Versioning Standards

- `dataset_id`: `ds://{domain}/{name}`, avoid env prefixes.
- `schema.name`: `{name}_v{major}` (e.g., `minute_rt_v1`).
- `schema.version`: `major.minor.patch`; bump major on incompatible changes.
- `partition`: standardize on `date+sym` or `trade_date+sym`.
- `tier`: only `gold/silver/bronze`.

Notes:

- Naming and versioning are the first governance gate.
- Production forbids `tmp/test/dev` naming.
