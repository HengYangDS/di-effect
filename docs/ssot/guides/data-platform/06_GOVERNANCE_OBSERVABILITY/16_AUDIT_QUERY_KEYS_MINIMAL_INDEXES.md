# Audit Query Keys - Minimal Indexes

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../06_GOVERNANCE_OBSERVABILITY.md](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Make audit search fast and reliable across systems.

Key takeaways:

- Keys are stable across adapters.
- Indexing focuses on provenance and traceability.
- Storage-specific indexes can extend these.

| Key               | Purpose                                      |
| ----------------- | -------------------------------------------- |
| `run_id`          | trace a full execution                       |
| `script.hash`     | script registry integrity and rollback audit |
| `release.version` | deployment provenance                        |
| `principal`       | access and approval                          |
| `resource`        | dataset or script                            |
| `event`           | lifecycle stage                              |
| `time`            | time window queries                          |

Notes:

- Index keys are storage-specific.
- Keep canonical names in logs for portability.

---
