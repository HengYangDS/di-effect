# Core Code Examples - Index

- **Document version**: 2.2
- **Last Updated**: 2026-03-01
- **Purpose**: Navigation hub for canonical code examples referenced by all design documents
- **Status**: Active
- **Reference map**: [Usage Guides Index](README.md)

---

## Overview

This document serves as the **Single Source of Truth (SSOT)** navigation index for all canonical
code examples referenced across the design docs.

The examples have been organized into 5 focused modules for better maintainability and navigation.

---

## Module Structure

| Module                   | File                                                                           | Description                                                     | Lines |
| ------------------------ | ------------------------------------------------------------------------------ | --------------------------------------------------------------- | ----- |
| **Main Index**           | 01_CODE_EXAMPLES.md                                                            | This file - navigation hub                                      | ~150  |
| **Basic Usage**          | [Core Code Examples - Basic Usage](04_BASIC_USAGE.md)                          | Basic DI, Scopes, Effect Monad                                  | ~300  |
| **Advanced Features**    | [Core Code Examples - Advanced Features](05_ADVANCED_FEATURES.md)              | Concurrency, Async, Constructor Injection, Type System, Testing | ~350  |
| **Optimization & Error** | [Core Code Examples - Optimization & Error Handling](06_OPTIMIZATION_ERROR.md) | Performance, Error Handling, Visualization                      | ~200  |
| **Conventions & Types**  | [Core Code Examples - Conventions & Types](07_CONVENTIONS_TYPES.md)            | Naming Standards, Advanced Type System                          | ~250  |
| **Application Patterns** | [Core Code Examples - Application Patterns](08_APPLICATION_PATTERNS.md)        | Application-Layer Minimization Patterns                         | ~900  |

---

## Quick Navigation by Category

### Core Concepts

- [Basic Dependency Injection](04_BASIC_USAGE.md#basic-dependency-injection) - `BASIC-DI-001`
- [Scope Management](04_BASIC_USAGE.md#scope-management) - `SCOPE-001`
- [Lazy Evaluation & Circular Dependencies](04_BASIC_USAGE.md#circular-dependency-handling---lazy)
  \- `LAZY-001`

### Effect System

- [Effect Basics](04_BASIC_USAGE.md#effect-basics) - `EFFECT-001`
- [Result Monad Operations](04_BASIC_USAGE.md#result-monad-operations) - `RESULT-001`
- [Custom Effect Types](05_ADVANCED_FEATURES.md#custom-effect-type) - `CUSTOM-EFFECT-001`

### Advanced Features

- [Multi-Threading Concurrency](05_ADVANCED_FEATURES.md#multi-threading-concurrency) -
  `CONCURRENT-001`
- [Async Execution](05_ADVANCED_FEATURES.md#async-execution) - `ASYNC-001`
- [Constructor Injection](05_ADVANCED_FEATURES.md#constructor-injection) - `CONSTRUCTOR-001`

### Type System

- [Computation Type](05_ADVANCED_FEATURES.md#computation-type) - `COMPUTATION-001`
- [Centralized TypeVar Management](07_CONVENTIONS_TYPES.md#centralized-typevar-management) -
  `TYPEVAR-001`
- [Variance Decision Rules](07_CONVENTIONS_TYPES.md#variance-decision-rules) - `VARIANCE-001`

### Testing

- [DI Testing](05_ADVANCED_FEATURES.md#di-testing) - `TEST-DI-001`
- [Effect Testing](05_ADVANCED_FEATURES.md#effect-testing) - `TEST-EFFECT-001`

### Performance

- [Progressive Compilation](06_OPTIMIZATION_ERROR.md#progressive-compilation) -
  `PERF-COMPILE-001`
- [Signature Cache](06_OPTIMIZATION_ERROR.md#signature-cache) - `PERF-CACHE-001`

### Error Handling

- [Dependency Not Found](06_OPTIMIZATION_ERROR.md#dependency-not-found) - `ERROR-DEP-001`
- [Circular Dependency Error](06_OPTIMIZATION_ERROR.md#circular-dependency-error) -
  `ERROR-CYCLE-001`

### Visualization

- [Dependency Graph Export](06_OPTIMIZATION_ERROR.md#dependency-graph-export) - `VIZ-GRAPH-001`

### Naming & Conventions

- [Standard Terminology Mapping](07_CONVENTIONS_TYPES.md#standard-terminology-mapping) -
  `NAMING-001`

### Application Patterns (21 patterns)

See [Core Code Examples - Application Patterns](08_APPLICATION_PATTERNS.md) for comprehensive application-layer
minimization patterns including:

- Registry Module Packs
- Config Management
- Provider Templates
- Test Harnesses
- Spec-Based Composition
- And 16 more patterns...

---

## Usage Notes

### Reference Format

Other documents should reference examples like:

```markdown
Full example: see [CODE_EXAMPLES 04 §1.1 Basic Dependency Injection](04_BASIC_USAGE.md#basic-dependency-injection)
```

Or with Example ID:

```markdown
See example `BASIC-DI-001` in CODE_EXAMPLES 04
```

### Maintenance Rules

1. All code examples must be runnable
1. Every example includes complete type annotations
1. Every example has a corresponding test
1. When code changes, update all referencing documents
1. Keep Example IDs unique across all modules
1. Update version history in each affected module

---

## Document Navigation

- **Next**: [Basic Usage](04_BASIC_USAGE.md)
- **Parent**: [Usage Guides Index](../README.md)

**Navigation**:

- [Core Code Examples - Basic Usage](04_BASIC_USAGE.md)
- [Core Code Examples - Advanced Features](05_ADVANCED_FEATURES.md)
- [Core Code Examples - Optimization & Error Handling](06_OPTIMIZATION_ERROR.md)
- [Core Code Examples - Conventions & Types](07_CONVENTIONS_TYPES.md)
- [Core Code Examples - Application Patterns](08_APPLICATION_PATTERNS.md)

---

## Version History

| Version | Date       | Changes                                                                |
| ------- | ---------- | ---------------------------------------------------------------------- |
| 2.2     | 2026-02-20 | Re-include application patterns module                                 |
| 2.1     | 2026-02-20 | Align module list with numbered usage sub-guides                       |
| 2.0     | 2026-02-20 | Restructured into 5 focused modules for better maintainability         |
| 1.5     | 2026-02-01 | Added Application-Layer Minimization Patterns (Section 11)             |
| 1.4     | 2026-01-31 | Align hook examples with event envelope; rename dependency cycle error |
| 1.3     | 2026-01-26 | Replace print side effects with data-return patterns                   |
| 1.2     | 2026-01-26 | Normalize SystemSpec version + validation across spec examples         |
| 1.0     | 2026-01-22 | Initial version, extracted from 00-05 docs                             |

---

## Maintenance Checklist

Before modifying these modules, confirm:

- [ ] All code examples pass unit tests
- [ ] Type annotations are complete and correct
- [ ] Referencing documents are updated
- [ ] Version history is updated in affected modules
- [ ] Example IDs remain unique across all modules
- [ ] Navigation links are correct

**Document owner**: DI+Effect framework team **Review cadence**: Required before every release
