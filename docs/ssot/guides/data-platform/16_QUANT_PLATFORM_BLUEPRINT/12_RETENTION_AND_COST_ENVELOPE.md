# Retention and Cost Envelope

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a domain-level retention and cost control baseline.

Envelope by domain (baseline, adjust per tier):

| Domain              | Hot retention | Warm retention | Cold retention | Cost driver     | Guardrail                 |
| ------------------- | ------------- | -------------- | -------------- | --------------- | ------------------------- |
| tick/quote/snapshot | 7-30 days     | 90-180 days    | 3-5 years      | raw volume      | compress + strict hot TTL |
| minute bars         | 180-365 days  | 2-3 years      | 5+ years       | query volume    | downsample + cache        |
| daily bars + adj    | 3+ years      | 5+ years       | 7+ years       | low volume      | keep full history         |
| fundamentals        | 3+ years      | 5+ years       | 7+ years       | long history    | PIT compaction            |
| alternative data    | 90-180 days   | 1-2 years      | 3+ years       | schema drift    | schema version gates      |
| governance/lineage  | 1+ years      | 2+ years       | 3+ years       | metadata growth | index pruning             |

Budget anchors:

- Data budget: 20M RMB; treat as annual storage + vendor + egress pool.
- Aim to keep hot store \<= 20-30% of data budget; cold store \<= 40-50%.
- Reserve 10-15% for replays and backfills.

Policy bindings:

- `lifecycle.retention_days` defines hot/warm TTL.
- `lifecycle.archive_uri` defines cold storage location.
- `catalog.tier` sets default retention + SLOs; override only with approval.

Notes:

- Always measure actual dataset size before extending hot retention.
- Use `resource.queue` and `resource.concurrency` caps to limit expensive backfills.
