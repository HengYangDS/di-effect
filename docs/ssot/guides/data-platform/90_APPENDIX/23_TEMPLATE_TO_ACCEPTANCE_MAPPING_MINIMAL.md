# Template-to-Acceptance Mapping (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Map template checklist items to Integration Acceptance Checklist (Minimum) acceptance
> items.

| Template checklist item                                           | Acceptance item (Integration Acceptance Checklist (Minimum)) |
| ----------------------------------------------------------------- | ------------------------------------------------------------ |
| `catalog.name` + `tier`                                           | Catalog/data map                                             |
| `schema.name/version`                                             | Catalog/data map                                             |
| `lineage.emit`                                                    | Lineage                                                      |
| `quality.profile`                                                 | Data quality                                                 |
| `obs.freshness_sla_s`                                             | Data quality + freshness                                     |
| `audit.sink`                                                      | API/sharing or Audit                                         |
| `source.candidates` + `source.failover.mode` + `source.degrade.*` | Source resilience                                            |

Notes:

- This mapping is minimal; expand per org policy.
- Use Signal Dictionary (Minimal) signals as the verification mechanism.

## Operational Evidence Mapping (Minimal)

> **Goal**: Tie acceptance artifacts to Integration Acceptance Checklist (Minimum) checks.

| Evidence artifact       | Acceptance item (Integration Acceptance Checklist (Minimum)) |
| ----------------------- | ------------------------------------------------------------ |
| `sla_metrics.csv`       | Data quality + freshness                                     |
| `quality_report.json`   | Data quality                                                 |
| `lineage_snapshot.json` | Lineage                                                      |
| `diff_report.md`        | Consistency                                                  |
| `runbook.md`            | Operations                                                   |
| `release_notes.md`      | Releases                                                     |

Notes:

- Store artifacts in the audit sink or CI evidence bucket.
- Keep dataset ids and `release.version` in filenames where possible.
