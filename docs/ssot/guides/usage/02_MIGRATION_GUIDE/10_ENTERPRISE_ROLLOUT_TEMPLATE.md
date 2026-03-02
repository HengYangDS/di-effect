# Enterprise Rollout Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

Use this template for production migrations. Maintain one copy per service or program.

## Template Fields

| Field          | Description                          | Example                           |
| -------------- | ------------------------------------ | --------------------------------- |
| Program        | Program or initiative name           | DI Core Adoption 2026Q1           |
| Owners         | Accountable owners (tech + business) | Platform Eng, Data Lead           |
| Scope          | Services or domains in scope         | pricing-api, risk-engine          |
| Risk level     | Low, medium, high                    | Medium                            |
| Change window  | Approved cutover window              | 2026-03-15 02:00-04:00 UTC        |
| Rollback owner | Responsible rollback lead            | SRE on-call                       |
| Evidence path  | Evidence directory                   | var/evidence/2026-03-15_migration |

### Rollout Phases

| Phase              | Goal                                  | Exit criteria                    | Required evidence                 | Rollback trigger                |
| ------------------ | ------------------------------------- | -------------------------------- | --------------------------------- | ------------------------------- |
| Phase 0: Inventory | Map dependencies and blast radius     | Dependency map signed off        | ADR references, registry snapshot | Unknown dependencies discovered |
| Phase 1: Dual-run  | Run old and new in parallel           | Metrics parity for agreed window | RUN-70 policy + RUN-71 tests      | SLA or error budget breach      |
| Phase 2: Cutover   | Switch primary traffic to new runtime | 24-72h stable window             | Production dashboards, logs       | Latency or error regression     |
| Phase 3: Cleanup   | Retire prior DI usage                 | No prior imports for 2 releases  | Lint checks, dependency audit     | Prior imports still present     |

Notes:

- Store logs and reports under the evidence path.
- Use RUN-70 and RUN-71 as the minimum proof gates for cutover.
- Capture a rollback script and validated restore steps before Phase 2.
