# Script Registry Contract - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Define a minimal API and event surface for script artifacts.

Key takeaways:

- Pipelines store script ids/paths and hashes only.
- Registry controls approval and promotion.
- Events provide auditability.

| Endpoint                    | Method | Purpose               | Fields                                                    |
| --------------------------- | ------ | --------------------- | --------------------------------------------------------- |
| `/script-registry/register` | POST   | Register script       | `script.id`, `script.path`, `script.hash`, `script.owner` |
| `/script-registry/approve`  | POST   | Approve for promotion | `script.id`, `approver`, `tag`                            |
| `/script-registry/metadata` | GET    | Fetch metadata        | `script.id` -> metadata                                   |
| `/script-registry/resolve`  | GET    | Resolve content       | `script.id` -> path/hash                                  |

Events:

- `script.registered`, `script.approved`, `script.promoted`

Notes:

- The registry can be a repo + CI or a service.
- Pipelines store only script id/path and hash.
- Content access is gated by ACL.
