# Data Flow Mapping - Dask/Ray/Polars/Arrow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Show how compute and IO map to DSL metadata.

Key takeaways:

- Metadata is the unifying contract across runtimes.
- Data carriers change by system, but `inputs/outputs` stay stable.
- IO managers abstract serialization and storage.

| Use Case      | Step Type     | Data Carrier | Metadata                       |
| ------------- | ------------- | ------------ | ------------------------------ |
| Dask batch    | step adapter  | futures      | `resource.*`, `inputs/outputs` |
| Ray batch/ML  | remote runner | object refs  | `resource.*`, `inputs/outputs` |
| Polars ETL    | step function | DataFrame    | `schema.*`, `obs.*`            |
| Arrow interop | IO manager    | Arrow Table  | `schema.*`, `catalog.*`        |

Notes:

- Keep step functions pure.
- IO managers handle serialization and storage.
- Adapters enforce resource and retry policies.
