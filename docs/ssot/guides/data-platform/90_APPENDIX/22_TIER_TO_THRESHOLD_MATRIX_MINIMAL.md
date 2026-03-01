# Tier-to-Threshold Matrix (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Provide a single view from tier to signals and evidence.

| Tier   | Signal focus                  | Threshold hint                  | Evidence artifact       | Acceptance reference           |
| ------ | ----------------------------- | ------------------------------- | ----------------------- | ------------------------------ |
| Gold   | freshness + quality + lineage | `obs.freshness_sla_s` \<= 3600  | lineage export snapshot | Q: Lineage + Catalog + Quality |
| Silver | freshness + quality           | `obs.freshness_sla_s` \<= 14400 | quality report          | Q: Catalog + Quality           |
| Bronze | freshness (best-effort)       | `obs.freshness_sla_s` \<= 86400 | audit log entry         | Q: Audit                       |

Notes:

- Use Integration Acceptance Checklist (Minimum) for acceptance evidence.
- Use Canary and Rollback Template (Minimal) for canary/rollback decisions.
- This matrix ties tier to acceptance gates; adjust per org policy.
- Template checklist mapping is in Template-to-Acceptance Mapping (Minimal).
