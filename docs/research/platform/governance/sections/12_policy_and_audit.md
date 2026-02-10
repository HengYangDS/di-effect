# 12 Policy and Audit

## 12.1 Cross-Team Sharing and Accountability

- Define shared ownership and escalation paths.
- Capture responsibilities in `ownership.team` and RACI.
- Ensure shared datasets have clear SLA and quality owners.

## 12.2 Break-Glass Access Policy

- Emergency access requires approval and time-bound tokens.
- Log all break-glass actions and reason codes.
- Auto-revoke after window expires.

## 12.3 Error Budget Burn and Monitoring

- Track burn rates against monthly error budgets.
- Trigger degradation or throttling on budget overrun.
- Use burn metrics to prioritize reliability work.

## 12.4 Lineage Coverage and Integrity Checks

- Measure coverage ratio for inputs/outputs.
- Validate lineage completeness and freshness.
- Fail releases when critical lineage is missing.

## 12.5 Data Map Change Audit and Rollback

- Record all data map changes with `event_id` and diff.
- Support rollback to previous versions.
- Include change approvals in audit logs.

## 12.6 Export Approval and Whitelist

- Exports require approval and whitelist enforcement.
- Record `export_event` with destination and scope.
- Block non-whitelisted destinations.

## 12.7 Masked Sharing and Minimization

- Share only required fields.
- Apply masking policies per role.
- Record policy versions with audit events.

## 12.8 Sampling and Test Dataset Construction

- Generate test datasets with consistent schemas.
- Use masking and synthetic data where needed.
- Track source and version for reproducibility.

## 12.9 API/SDK Compatibility and Migration

- Maintain compatibility matrices by version.
- Provide migration guides and deprecation windows.
- Run contract tests across SDK versions.

## 12.10 Audit Retention and Immutable Logs

- Retain audit logs per compliance requirements.
- Store immutable logs for critical events.
- Periodically validate log integrity.
