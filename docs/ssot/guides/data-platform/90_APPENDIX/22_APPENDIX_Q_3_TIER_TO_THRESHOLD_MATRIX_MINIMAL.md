# Appendix Q.3: Tier-to-Threshold Matrix (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Provide a single view from tier to signals and evidence.

| Tier   | Signal focus                  | Threshold hint                  | Evidence artifact       | Acceptance reference           |
| ------ | ----------------------------- | ------------------------------- | ----------------------- | ------------------------------ |
| Gold   | freshness + quality + lineage | `obs.freshness_sla_s` \<= 3600  | lineage export snapshot | Q: Lineage + Catalog + Quality |
| Silver | freshness + quality           | `obs.freshness_sla_s` \<= 14400 | quality report          | Q: Catalog + Quality           |
| Bronze | freshness (best-effort)       | `obs.freshness_sla_s` \<= 86400 | audit log entry         | Q: Audit                       |

Notes:

- Use Appendix Q for acceptance evidence.
- Use Appendix R for canary/rollback decisions.
- This matrix ties tier to acceptance gates; adjust per org policy.
- Template checklist mapping is in Appendix Q.4.

---
