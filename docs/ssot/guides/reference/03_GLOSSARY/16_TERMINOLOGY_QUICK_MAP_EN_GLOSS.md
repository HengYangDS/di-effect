# 12. Terminology Quick Map - EN Gloss

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

### 12.1 Core Concepts

| Term                 | Gloss (EN)                      | Category                                 |
| -------------------- | ------------------------------- | ---------------------------------------- |
| Dependency Injection | dependency injection            | Design pattern                           |
| Effect               | effect                          | Monad type                               |
| Result               | result                          | Monad type                               |
| **Success**          | success branch                  | Result constructor (enterprise standard) |
| **Failure**          | failure branch                  | Result constructor (enterprise standard) |
| Computation          | computation                     | Abstract type                            |
| Injector             | injector                        | Core class                               |
| Registry             | registry                        | Core class                               |
| Scope                | scope                           | Lifecycle                                |
| Lazy                 | lazy proxy                      | Utility type                             |
| **R**                | dependency type (generic)       | Type variable (Requirement)              |
| **E**                | error type (generic)            | Type variable (Error)                    |
| **T**                | value type (generic)            | Type variable (Type)                     |
| **dep**              | dependency (metadata attribute) | Term (infrastructure team)               |
| **ctx**              | context (runtime value)         | Term (application developers)            |

### 12.2 Operation Terms

| Term         | Gloss (EN)    | Category                                |
| ------------ | ------------- | --------------------------------------- |
| flat_map     | flat map      | Monad operation                         |
| map          | map           | Functor operation                       |
| pure         | pure          | Constructor operation                   |
| run          | run           | Execution operation                     |
| register     | register      | Registry operation                      |
| resolve      | resolve       | Registry operation                      |
| override     | override      | Testing operation                       |
| is_success   | check success | Result operation (enterprise standard)  |
| is_failure   | check failure | Result operation (enterprise standard)  |
| error_chain  | error chain   | Result operation (enterprise extension) |
| with_tracing | add tracing   | Result operation (enterprise feature)   |
| with_audit   | add audit     | Result operation (enterprise extension) |

---
