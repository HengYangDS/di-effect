# Core Code Examples - Index

- **Document version**: 2.2
- **Last Updated**: 2026-03-01
- **Purpose**: Navigation hub for canonical code examples referenced by all design documents
- **Status**: Active
- **Reference map**: [Usage Guides Index](README.md)

## Overview

This document owns the navigation index for canonical code examples referenced across the design
docs. The examples themselves own the executable details in their local sections and files.

The examples have been organized into 5 focused modules for better maintainability and navigation.

---

## Module Structure

| Module                   | File                                                                 | Description                                                     | Lines |
| ------------------------ | -------------------------------------------------------------------- | --------------------------------------------------------------- | ----- |
| **Main Index**           | code-examples.md                                                     | This file - navigation hub                                      | ~150  |
| **Basic Usage**          | [Core Concepts](#core-concepts)                                      | Basic DI, Scopes, Effect Monad                                  | ~300  |
| **Advanced Features**    | [Advanced Features](#advanced-features)                              | Concurrency, Async, Constructor Injection, Type System, Testing | ~350  |
| **Optimization & Error** | [Performance](#performance) / [Error Handling](#error-handling)      | Performance, Error Handling, Visualization                      | ~200  |
| **Conventions & Types**  | [Naming & Conventions](#naming--conventions)                         | Naming Standards, Advanced Type System                          | ~250  |
| **Application Patterns** | [Core Code Examples - Application Patterns](application-patterns.md) | Application-Layer Minimization Patterns                         | ~900  |

---

## Quick Navigation by Category

### Core Concepts

- [Basic Dependency Injection](#core-concepts) - `BASIC-DI-001`
- [Scope Management](#core-concepts) - `SCOPE-001`
- [Lazy Evaluation & Circular Dependencies][guide-basic-usage-circular-dependency-handling-lazy] -
  `LAZY-001`

### Effect System

- [Effect Basics](#effect-system) - `EFFECT-001`
- [Result Monad Operations](#effect-system) - `RESULT-001`
- [Custom Effect Types](#effect-system) - `CUSTOM-EFFECT-001`

### Advanced Features

- [Multi-Threading Concurrency](#advanced-features) - `CONCURRENT-001`
- [Async Execution](#advanced-features) - `ASYNC-001`
- [Constructor Injection](#advanced-features) - `CONSTRUCTOR-001`

### Type System

- [Computation Type](#type-system) - `COMPUTATION-001`
- [Centralized TypeVar Management](#type-system) - `TYPEVAR-001`
- [Variance Decision Rules](#type-system) - `VARIANCE-001`

### Testing

- [DI Testing](#testing) - `TEST-DI-001`
- [Effect Testing](#testing) - `TEST-EFFECT-001`

### Performance

- [Progressive Compilation](#performance) - `PERF-COMPILE-001`
- [Signature Cache](#performance) - `PERF-CACHE-001`

### Error Handling

- [Dependency Not Found](#error-handling) - `ERROR-DEP-001`
- [Circular Dependency Error](#error-handling) - `ERROR-CYCLE-001`

### Visualization

- [Dependency Graph Export](#visualization) - `VIZ-GRAPH-001`

### Naming & Conventions

- [Standard Terminology Mapping](#naming--conventions) - `NAMING-001`

### Application Patterns (21 patterns)

See [Core Code Examples - Application Patterns](application-patterns.md) for comprehensive
application-layer minimization patterns including:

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
Full example: see [CODE_EXAMPLES 04 §1.1 Basic Dependency Injection](#core-concepts)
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

- **Next**: [Core Concepts](#core-concepts)
- **Parent**: [Usage Guides Index](../README.md)

**Navigation**:

- [Core Concepts](#core-concepts)
- [Advanced Features](#advanced-features)
- [Performance](#performance)
- [Naming & Conventions](#naming--conventions)
- [Core Code Examples - Application Patterns](application-patterns.md)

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

[guide-basic-usage-circular-dependency-handling-lazy]: #core-concepts
