# ADR Quick Index

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

| ADR | Decision                    | Code Surface                         |
| --- | --------------------------- | ------------------------------------ |
| 001 | Immutability                | `di_effect_compat.attrs.frozen`      |
| 002 | Five-layer architecture     | effect/computation/injector layering |
| 003 | Effect standardization      | Result + Effect + Computation        |
| 004 | Injector.run returns Result | `def run() -> Result[E, T]`          |
| 005 | Scope management            | Scope/ScopeManager                   |
| 010 | AsyncInjector               | `asyncio.gather`                     |
| 012 | ThreadSafeInjector          | lock-free reads + scope write locks  |
| 013 | Progressive compilation     | `registry._version`                  |
| 018 | Mermaid + JSON              | `to_mermaid()`, `to_json()`          |

---
