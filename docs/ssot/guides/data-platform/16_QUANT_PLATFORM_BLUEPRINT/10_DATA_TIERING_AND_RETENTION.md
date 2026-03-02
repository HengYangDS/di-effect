# Data Tiering and Retention

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide baseline retention and storage classes for quant datasets.

Baseline tiering (adjust by volume and budget):

| Dataset type        | Hot store (DolphinDB) | Warm store (DolphinDB compressed) | Cold store               | Baseline retention |
| ------------------- | --------------------- | --------------------------------- | ------------------------ | ------------------ |
| tick/quote/snapshot | 7-30 days             | 90-180 days                       | object storage (Parquet) | 3-5 years          |
| minute bars         | 180-365 days          | 2-3 years                         | object storage           | 5+ years           |
| daily bars + adj    | 3+ years              | 5+ years                          | object storage           | 7+ years           |
| fundamentals        | 3+ years              | 5+ years                          | object storage           | 7+ years           |
| analyst/news        | 90-180 days           | 1-2 years                         | object storage           | 3+ years           |
| PIT meta (zipper)   | 3+ years              | 5+ years                          | object storage           | 7+ years           |
| lineage/catalog     | 1+ years              | 2+ years                          | object storage           | 3+ years           |

Policy hooks:

- `catalog.tier` drives storage class and access tier.
- `lifecycle.retention_days` controls hot and warm retention.
- `lifecycle.archive_uri` points to cold storage location.

Notes:

- Hot retention is tuned for SLA and query latency, not for compliance.
- Cold storage is the audit anchor for long history and replays.
