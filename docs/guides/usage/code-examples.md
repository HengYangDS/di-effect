# Core Code Examples - Index

- **Document version**: 2.2
- **Last Updated**: 2026-03-01
- **Purpose**: Navigation hub for canonical code examples referenced by all design documents
- **Status**: Active
- **Reference map**: [Usage Guides Index](README.md)

## Overview

This document serves as the **Single Source of Truth (SSOT)** navigation index for all canonical
code examples referenced across the design docs.

The examples have been organized into 5 focused modules for better maintainability and navigation.

______________________________________________________________________

## Module Structure

| Module                   | File                                                                        | Description                                                     | Lines |
| ------------------------ | --------------------------------------------------------------------------- | --------------------------------------------------------------- | ----- |
| **Main Index**           | code-examples.md                                                            | This file - navigation hub                                      | ~150  |
| **Basic Usage**          | [Core Code Examples - Basic Usage](basic-usage.md)                          | Basic DI, Scopes, Effect Monad                                  | ~300  |
| **Advanced Features**    | [Core Code Examples - Advanced Features](advanced-features.md)              | Concurrency, Async, Constructor Injection, Type System, Testing | ~350  |
| **Optimization & Error** | [Core Code Examples - Optimization & Error Handling](optimization-error.md) | Performance, Error Handling, Visualization                      | ~200  |
| **Conventions & Types**  | [Core Code Examples - Conventions & Types](conventions-types.md)            | Naming Standards, Advanced Type System                          | ~250  |
| **Application Patterns** | [Core Code Examples - Application Patterns](application-patterns.md)        | Application-Layer Minimization Patterns                         | ~900  |

______________________________________________________________________

## Quick Navigation by Category

### Core Concepts

- [Basic Dependency Injection](basic-usage.md#basic-dependency-injection) - `BASIC-DI-001`
- [Scope Management](basic-usage.md#scope-management) - `SCOPE-001`
- [Lazy Evaluation & Circular Dependencies](basic-usage.md#circular-dependency-handling---lazy)
  \- `LAZY-001`

### Effect System

- [Effect Basics](basic-usage.md#effect-basics) - `EFFECT-001`
- [Result Monad Operations](basic-usage.md#result-monad-operations) - `RESULT-001`
- [Custom Effect Types](advanced-features.md#custom-effect-type) - `CUSTOM-EFFECT-001`

### Advanced Features

- [Multi-Threading Concurrency](advanced-features.md#multi-threading-concurrency) -
  `CONCURRENT-001`
- [Async Execution](advanced-features.md#async-execution) - `ASYNC-001`
- [Constructor Injection](advanced-features.md#constructor-injection) - `CONSTRUCTOR-001`

### Type System

- [Computation Type](advanced-features.md#computation-type) - `COMPUTATION-001`
- [Centralized TypeVar Management](conventions-types.md#centralized-typevar-management) -
  `TYPEVAR-001`
- [Variance Decision Rules](conventions-types.md#variance-decision-rules) - `VARIANCE-001`

### Testing

- [DI Testing](advanced-features.md#di-testing) - `TEST-DI-001`
- [Effect Testing](advanced-features.md#effect-testing) - `TEST-EFFECT-001`

### Performance

- [Progressive Compilation](optimization-error.md#progressive-compilation) -
  `PERF-COMPILE-001`
- [Signature Cache](optimization-error.md#signature-cache) - `PERF-CACHE-001`

### Error Handling

- [Dependency Not Found](optimization-error.md#dependency-not-found) - `ERROR-DEP-001`
- [Circular Dependency Error](optimization-error.md#circular-dependency-error) -
  `ERROR-CYCLE-001`

### Visualization

- [Dependency Graph Export](optimization-error.md#dependency-graph-export) - `VIZ-GRAPH-001`

### Naming & Conventions

- [Standard Terminology Mapping](conventions-types.md#standard-terminology-mapping) -
  `NAMING-001`

### Application Patterns (21 patterns)

See [Core Code Examples - Application Patterns](application-patterns.md) for comprehensive
application-layer
minimization patterns including:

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
Full example: see [CODE_EXAMPLES 04 §1.1 Basic Dependency Injection](basic-usage.md#basic-dependency-injection)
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

- **Next**: [Basic Usage](basic-usage.md)
- **Parent**: [Usage Guides Index](../README.md)

**Navigation**:

- [Core Code Examples - Basic Usage](basic-usage.md)
- [Core Code Examples - Advanced Features](advanced-features.md)
- [Core Code Examples - Optimization & Error Handling](optimization-error.md)
- [Core Code Examples - Conventions & Types](conventions-types.md)
- [Core Code Examples - Application Patterns](application-patterns.md)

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

**Document owner**: DI+Effect framework team **Review cadence**: Required before every release
