# Core Code Examples - Index

- **Document version**: 2.2
- **Last Updated**: 2026-02-20
- **Purpose**: Navigation hub for canonical code examples referenced by all design documents
- **Status**: Active
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Overview

This document serves as the **Single Source of Truth (SSOT)** navigation index for all canonical code examples referenced across the design docs.

The examples have been organized into 5 focused modules for better maintainability and navigation.

______________________________________________________________________

## Module Structure

| Module                   | File                                                     | Description                                                     | Lines |
| ------------------------ | -------------------------------------------------------- | --------------------------------------------------------------- | ----- |
| **Main Index**           | 01_CODE_EXAMPLES.md                                      | This file - navigation hub                                      | ~150  |
| **Basic Usage**          | [04_BASIC_USAGE.md](04_BASIC_USAGE.md)                   | Basic DI, Scopes, Effect Monad                                  | ~300  |
| **Advanced Features**    | [05_ADVANCED_FEATURES.md](05_ADVANCED_FEATURES.md)       | Concurrency, Async, Constructor Injection, Type System, Testing | ~350  |
| **Optimization & Error** | [06_OPTIMIZATION_ERROR.md](06_OPTIMIZATION_ERROR.md)     | Performance, Error Handling, Visualization                      | ~200  |
| **Conventions & Types**  | [07_CONVENTIONS_TYPES.md](07_CONVENTIONS_TYPES.md)       | Naming Standards, Advanced Type System                          | ~250  |
| **Application Patterns** | [08_APPLICATION_PATTERNS.md](08_APPLICATION_PATTERNS.md) | Application-Layer Minimization Patterns                         | ~900  |

______________________________________________________________________

## Quick Navigation by Category

### Core Concepts

- [Basic Dependency Injection](04_BASIC_USAGE.md#11-basic-dependency-injection) - `BASIC-DI-001`
- [Scope Management](04_BASIC_USAGE.md#12-scope-management) - `SCOPE-001`
- [Lazy Evaluation & Circular Dependencies](04_BASIC_USAGE.md#13-circular-dependency-handling---lazy) - `LAZY-001`

### Effect System

- [Effect Basics](04_BASIC_USAGE.md#21-effect-basics) - `EFFECT-001`
- [Result Monad Operations](04_BASIC_USAGE.md#22-result-monad-operations) - `RESULT-001`
- [Custom Effect Types](05_ADVANCED_FEATURES.md#42-custom-effect-type) - `CUSTOM-EFFECT-001`

### Advanced Features

- [Multi-Threading Concurrency](05_ADVANCED_FEATURES.md#31-multi-threading-concurrency) - `CONCURRENT-001`
- [Async Execution](05_ADVANCED_FEATURES.md#32-async-execution) - `ASYNC-001`
- [Constructor Injection](05_ADVANCED_FEATURES.md#33-constructor-injection) - `CONSTRUCTOR-001`

### Type System

- [Computation Type](05_ADVANCED_FEATURES.md#41-computation-type) - `COMPUTATION-001`
- [Centralized TypeVar Management](07_CONVENTIONS_TYPES.md#101-centralized-typevar-management) - `TYPEVAR-001`
- [Variance Decision Rules](07_CONVENTIONS_TYPES.md#102-variance-decision-rules) - `VARIANCE-001`

### Testing

- [DI Testing](05_ADVANCED_FEATURES.md#51-di-testing) - `TEST-DI-001`
- [Effect Testing](05_ADVANCED_FEATURES.md#52-effect-testing) - `TEST-EFFECT-001`

### Performance

- [Progressive Compilation](06_OPTIMIZATION_ERROR.md#61-progressive-compilation) - `PERF-COMPILE-001`
- [Signature Cache](06_OPTIMIZATION_ERROR.md#62-signature-cache) - `PERF-CACHE-001`

### Error Handling

- [Dependency Not Found](06_OPTIMIZATION_ERROR.md#71-dependency-not-found) - `ERROR-DEP-001`
- [Circular Dependency Error](06_OPTIMIZATION_ERROR.md#72-circular-dependency-error) - `ERROR-CYCLE-001`

### Visualization

- [Dependency Graph Export](06_OPTIMIZATION_ERROR.md#81-dependency-graph-export) - `VIZ-GRAPH-001`

### Naming & Conventions

- [Standard Terminology Mapping](07_CONVENTIONS_TYPES.md#91-standard-terminology-mapping) - `NAMING-001`

### Application Patterns (21 patterns)

See [08_APPLICATION_PATTERNS.md](08_APPLICATION_PATTERNS.md) for comprehensive application-layer minimization patterns including:

- Registry Module Packs
- Config Management
- Provider Templates
- Test Harnesses
- Spec-Based Composition
- And 16 more patterns...

______________________________________________________________________

## Usage Notes

### Reference Format

Other documents should reference examples like:

```markdown
Full example: see [CODE_EXAMPLES 04 §1.1 Basic Dependency Injection](04_BASIC_USAGE.md#11-basic-dependency-injection)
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

______________________________________________________________________

## Document Navigation

- **Next**: [04 Basic Usage](04_BASIC_USAGE.md)
- **Parent**: [Usage Guides Index](../README.md)

**Navigation**:

- [04_BASIC_USAGE](04_BASIC_USAGE.md)
- [05_ADVANCED_FEATURES](05_ADVANCED_FEATURES.md)
- [06_OPTIMIZATION_ERROR](06_OPTIMIZATION_ERROR.md)
- [07_CONVENTIONS_TYPES](07_CONVENTIONS_TYPES.md)
- [08_APPLICATION_PATTERNS](08_APPLICATION_PATTERNS.md)

______________________________________________________________________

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

______________________________________________________________________

## Maintenance Checklist

Before modifying these modules, confirm:

- [ ] All code examples pass unit tests
- [ ] Type annotations are complete and correct
- [ ] Referencing documents are updated
- [ ] Version history is updated in affected modules
- [ ] Example IDs remain unique across all modules
- [ ] Navigation links are correct

**Document owner**: DI+Effect framework team
**Review cadence**: Required before every release
