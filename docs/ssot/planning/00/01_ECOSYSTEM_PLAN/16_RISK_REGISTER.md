# 16. Risk Register

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_ECOSYSTEM_PLAN.md](../01_ECOSYSTEM_PLAN.md)

| Risk                   | Impact                           | Mitigation                           |
| ---------------------- | -------------------------------- | ------------------------------------ |
| Core bloat             | Slower startup, larger footprint | Enforce stdlib split and extensions  |
| DepKey confusion       | Mis-registered deps              | Explicit alias mapping rules         |
| Scope semantics drift  | Runtime bugs                     | ADR update + tests for session scope |
| Observability coupling | Hidden deps                      | Keep exporters in extension packages |
| Compat sprawl          | Extra package overhead           | Keep compat minimal and stable       |

---
