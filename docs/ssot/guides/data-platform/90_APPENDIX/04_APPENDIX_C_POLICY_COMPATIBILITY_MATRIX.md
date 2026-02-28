# Appendix C: Policy Compatibility Matrix

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Show which policies are native, mapped, or external per orchestrator.

Key takeaways:

- Native support varies by orchestrator.
- External policies are enforced by adapters or services.

Legend: **Native** = built-in orchestrator support; **Mapped** = via adapter mapping; **External** =
via extension services.

### C.1 Orchestrator Policies

| Policy            | Airflow  | Dagster  | Prefect  | DolphinScheduler |
| ----------------- | -------- | -------- | -------- | ---------------- |
| `partition.*`     | Native   | Native   | Mapped   | Mapped           |
| `backfill.*`      | Native   | Native   | Mapped   | Mapped           |
| `trigger.*`       | Mapped   | Native   | Native   | Mapped           |
| `resource.*`      | Native   | Mapped   | Native   | Native           |
| `sla.*`           | Native   | Mapped   | Native   | Mapped           |
| `release.version` | Mapped   | Mapped   | Mapped   | Mapped           |
| `checkpoint.*`    | External | External | External | External         |

### C.2 Data Policies

Data policies are External across all orchestrators for `quality.*`, `schema.*`, `catalog.*`,
`bi.*`, `lifecycle.*`, `cache.*`, `obs.*`. Also External: `sql.*`, `ddb.*`, `source.*`, `sink.*`,
`governance.*`. `lineage.emit` is Mapped across all.

Notes:

- External policies are handled by adapters or integration services.
- Mapped policies translate to native constructs where available.

---
