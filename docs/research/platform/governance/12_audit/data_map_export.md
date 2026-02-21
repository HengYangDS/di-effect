# 12 Policy and Audit: Data Map Audit

## GOV-12.05 Data Map Change Audit and Rollback

- Record all data map changes with `event_id` and diff.

- Support rollback to previous versions.

- Include change approvals in audit logs.

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-12.06 Export Approval and Whitelist

- Exports require approval and whitelist enforcement.
- Record `export_event` with destination and scope.
- Block non-whitelisted destinations.
