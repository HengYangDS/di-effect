---
Status: stable
Date: 2026-04-14
---

# Cross-Region and Lifecycle: Dependency Drills

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-10.07 Critical Dependency List and Drills

Dependency fields:

| Field      | Meaning            |
| ---------- | ------------------ |
| dataset_id | critical dataset   |
| upstream   | upstream deps      |
| downstream | key consumers      |
| tier       | gold/silver/bronze |
| rto/rpo    | recovery targets   |

Drills:

- Quarterly dependency failure drills.
- Results recorded in runbooks and audit.

Notes:

- Critical paths default to gold datasets.
- Dependency changes update data map lineage.