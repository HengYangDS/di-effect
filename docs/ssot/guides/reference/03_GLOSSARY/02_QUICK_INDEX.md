# Quick Index

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

> **How to use**: locate terms quickly by alphabet or frequency; use comparisons to resolve common
> confusions

### Core Terms - learn first

| Term                | Gloss (EN)  | Section  | Notes                                          |
| ------------------- | ----------- | -------- | ---------------------------------------------- |
| **Effect[R, E, T]** | effect      | 2.1, 8.1 | Core monad; R=dependencies / E=error / T=value |
| **Result[E, T]**    | result      | 2.2      | Success/Failure enterprise standard            |
| **dep**             | dependency  | 2.3      | DI metadata (3 chars, symmetric with ctx)      |
| **ctx**             | context     | 2.4      | Effect runtime value                           |
| **Computation**     | computation | 2.3      | Policy wrapper over Effect + metadata          |

- **Alphabet index**: C(Computation, ctx Section 2.3/2.4/3.2) | D(DI, dep Section 1.1/2.3/3.1) |
  E(Effect Section 2.1/8.1) | F(Failure Section 2.2) | I(Injector Section 1.1/4.1) | L(Lazy Section
  1.3) | R(Result, Registry, R Section 2.2/4.2/8.1) | S(Success, Scope Section 2.2/1.2) | T(T
  Section 8.1)
- **Category index**: Dependency injection (Injector, Registry Section 1.1/4.1/4.2) | Type system
  (Effect, Result Section 2.1/2.2/8.1) | Lifecycle (Scope Section 1.2) | Architecture (Dependency
  Graph Section 3.1/5.1) | Enterprise features (Success/Failure Section 2.2)

### Data Platform Terms

| Term                              | Gloss (EN)                    | Section | Notes                                       |
| --------------------------------- | ----------------------------- | ------- | ------------------------------------------- |
| **ds://**                         | dataset identifier            | 9.2     | Logical dataset id for metadata and lineage |
| **dfs://**                        | DolphinDB database path       | 9.2     | Physical DolphinDB database path            |
| **Deterministic export ordering** | deterministic export ordering | 9.2     | Adapter export stability gate               |
| **Local parity**                  | local parity                  | 9.2     | Local Injector vs adapter equivalence       |
| **Adapter parity**                | adapter parity                | 9.2     | Cross-orchestrator export equivalence       |
| **Strict validation**             | strict validation             | 9.2     | CI policy mode, errors on invalid metadata  |
| **Runtime context**               | runtime context               | 9.2     | Normalized AdapterContext fields            |

### Common Confusions

| Comparison                       | Key difference                                                      | See                |
| -------------------------------- | ------------------------------------------------------------------- | ------------------ |
| **R vs ctx**                     | Type-level (generic) vs value-level (runtime)                       | Section 2.4 FAQ Q2 |
| **dep vs ctx**                   | DI metadata layer vs Effect runtime layer                           | Section 2.4 FAQ Q4 |
| **dep vs resolved_dependencies** | Declared dep map (type-level) vs runtime resolved values            | Section 2.4        |
| **Effect vs Computation**        | Pure composition vs policy wrapper with metadata (dep/policy/hooks) | Section 2.3 FAQ Q6 |
| **Success/Failure vs Ok/Err**    | Enterprise self-documenting vs open-source shorthand                | Section 2.2 FAQ Q3 |
| **DI vs IoC**                    | Concrete implementation vs abstract design principle                | Section 1.1 FAQ Q7 |

---
