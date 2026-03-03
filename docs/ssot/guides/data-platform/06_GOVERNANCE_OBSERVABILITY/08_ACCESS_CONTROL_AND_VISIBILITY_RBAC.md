# Access Control and Visibility - RBAC

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Separate business logic from orchestration and limit visibility by role.

Key takeaways:

- Analysts own scripts; developers own orchestration.
- Secrets are platform-managed and never embedded in code.
- Audit visibility is role-scoped and redacted.

| Entity               | Analyst        | Developer       | Platform   | Runtime                  |
| -------------------- | -------------- | --------------- | ---------- | ------------------------ |
| Script body          | read/write own | no              | read       | read via service         |
| Script params schema | read           | read            | read/write | read                     |
| Pipeline graph       | read           | read/write      | read/write | read                     |
| Runtime config       | none           | read non-secret | read/write | read                     |
| Secrets              | none           | none            | manage     | fetch via secret manager |
| Data outputs         | read (own)     | no              | read       | read via service         |
| Audit logs           | read (own)     | read (masked)   | read/write | write                    |

Audit fields (minimum):

- `run_id`, `task_id`, `release.version`, `script.hash` (registry)
- `trigger.type`, `schedule_time`, `partition.key`
- `source.type`, `sink.type`, `quality.profile`
- `resource.queue`, `resource.concurrency`, `sla.max_duration_s`

Notes:

- The script registry enforces row-level ACL.
- Pipeline code stores only script ids/paths; the script registry stores hashes.
- Logs are redacted by governance policy.
- Lineage and observability export do not require script content access.
- `script.hash` is emitted from the script registry/audit payloads, not the policy registry
  (`di_effect_data/pkgdata/policy/registry.toml`).
- Audit fields are safe-encoded; PII is redacted per `governance.redact_keys`.
