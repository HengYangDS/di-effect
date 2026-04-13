# Archive Retention and Cleanup Policy

- **Status**: Active
- **Last Updated**: 2026-04-13
- **Reference map**: [Rules Index](../../../rules/README.md)

## Purpose

The `archive/` directories in this repository are intended for auditing, traceability, and historical
recovery during active transitions. They are **not** long-term storage for decommissioned or irrelevant
information.

______________________________________________________________________

## Retention Rules

| Category               | Typical Path                | Retention Period                | Action after Expiry               |
| :--------------------- | :-------------------------- | :------------------------------ | :-------------------------------- |
| **Spec Changes**       | `openspec/changes/archive/` | 90 days after closeout          | Permanent removal                 |
| **Kernel Bootstrap**   | `system/archive/`           | Until next kernel major version | Compressed archival or removal    |
| **Planning/ADR**       | `docs/*/archive/`           | 180 days after replacement      | Removal or summary-only retention |
| **Residual Artifacts** | `var/archive/` (local)      | 30 days                         | Automatic deletion                |

______________________________________________________________________

## Governance

- **Cleanup Frequency**: The `architecture-committee` or designated agents (e.g., Junie) will perform
  a full-repo archive audit every quarter.
- **Exceptions**: Documents with permanent regulatory or legal requirements must be moved to
  `docs/governance/legal/` or equivalent, rather than kept in `archive/`.
- **References**: Dead links to `archive/` must be removed from the primary documentation surface
  during the cleanup cycle.

______________________________________________________________________

## Cleanup Command

Maintainers can run the following to audit/prune based on file age:

```bash
# Example: list items in openspec archive older than 90 days
find openspec/changes/archive -type d -maxdepth 1 -mtime +90
```
