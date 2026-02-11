# 12 Policy and Audit: Data Map Audit

## 12.5 Data Map Change Audit and Rollback

- Record all data map changes with `event_id` and diff.
- Support rollback to previous versions.
- Include change approvals in audit logs.

## 12.6 Export Approval and Whitelist

- Exports require approval and whitelist enforcement.
- Record `export_event` with destination and scope.
- Block non-whitelisted destinations.
