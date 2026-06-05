---
Status: stable
Date: 2026-04-14
---

# Risk Register

- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

| Risk                   | Impact                           | Mitigation                                                |
| ---------------------- | -------------------------------- | --------------------------------------------------------- |
| Core bloat             | Slower startup, larger footprint | Enforce stdlib split and extensions                       |
| DepKey confusion       | Mis-registered deps              | Explicit alias mapping rules                              |
| Scope semantics drift  | Runtime bugs                     | ADR update + tests for session scope                      |
| Observability coupling | Hidden deps                      | Keep exporters in extension packages                      |
| Compatibility sprawl   | Extra package overhead           | Keep Python 3.12 stdlib imports direct; no compat package |
