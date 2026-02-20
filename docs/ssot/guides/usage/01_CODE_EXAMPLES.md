# Core Code Examples - Index

- **Document version**: 2.0
- **Last updated**: 2026-02-20
- **Purpose**: Navigation hub for canonical code examples referenced by all design documents
- **Status**: Active
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Overview

This document serves as the **Single Source of Truth (SSOT)** navigation index for all canonical code examples referenced across the design docs.

The examples have been organized into 6 focused modules for better maintainability and navigation.

---

## Module Structure

| Module | File | Description | Lines |
|--------|------|-------------|-------|
| **Main Index** | 01_CODE_EXAMPLES.md | This file - navigation hub | ~150 |
| **Basic Usage** | [01A_BASIC_USAGE.md](01A_BASIC_USAGE.md) | Basic DI, Scopes, Effect Monad | ~300 |
| **Advanced Features** | [01B_ADVANCED_FEATURES.md](01B_ADVANCED_FEATURES.md) | Concurrency, Async, Constructor Injection, Type System, Testing | ~350 |
| **Optimization & Error** | [01C_OPTIMIZATION_ERROR.md](01C_OPTIMIZATION_ERROR.md) | Performance, Error Handling, Visualization | ~200 |
| **Conventions & Types** | [01D_CONVENTIONS_TYPES.md](01D_CONVENTIONS_TYPES.md) | Naming Standards, Advanced Type System | ~250 |
| **Application Patterns** | [01E_APPLICATION_PATTERNS.md](01E_APPLICATION_PATTERNS.md) | Application-Layer Minimization Patterns | ~900 |

---

## Quick Navigation by Category

### Core Concepts
- [Basic Dependency Injection](01A_BASIC_USAGE.md#11-basic-dependency-injection) - `BASIC-DI-001`
- [Scope Management](01A_BASIC_USAGE.md#12-scope-management) - `SCOPE-001`
- [Lazy Evaluation & Circular Dependencies](01A_BASIC_USAGE.md#13-circular-dependency-handling---lazy) - `LAZY-001`

### Effect System
- [Effect Basics](01A_BASIC_USAGE.md#21-effect-basics) - `EFFECT-001`
- [Result Monad Operations](01A_BASIC_USAGE.md#22-result-monad-operations) - `RESULT-001`
- [Custom Effect Types](01B_ADVANCED_FEATURES.md#42-custom-effect-type) - `CUSTOM-EFFECT-001`

### Advanced Features
- [Multi-Threading Concurrency](01B_ADVANCED_FEATURES.md#31-multi-threading-concurrency) - `CONCURRENT-001`
- [Async Execution](01B_ADVANCED_FEATURES.md#32-async-execution) - `ASYNC-001`
- [Constructor Injection](01B_ADVANCED_FEATURES.md#33-constructor-injection) - `CONSTRUCTOR-001`

### Type System
- [Computation Type](01B_ADVANCED_FEATURES.md#41-computation-type) - `COMPUTATION-001`
- [Centralized TypeVar Management](01D_CONVENTIONS_TYPES.md#101-centralized-typevar-management) - `TYPEVAR-001`
- [Variance Decision Rules](01D_CONVENTIONS_TYPES.md#102-variance-decision-rules) - `VARIANCE-001`

### Testing
- [DI Testing](01B_ADVANCED_FEATURES.md#51-di-testing) - `TEST-DI-001`
- [Effect Testing](01B_ADVANCED_FEATURES.md#52-effect-testing) - `TEST-EFFECT-001`

### Performance
- [Progressive Compilation](01C_OPTIMIZATION_ERROR.md#61-progressive-compilation) - `PERF-COMPILE-001`
- [Signature Cache](01C_OPTIMIZATION_ERROR.md#62-signature-cache) - `PERF-CACHE-001`

### Error Handling
- [Dependency Not Found](01C_OPTIMIZATION_ERROR.md#71-dependency-not-found) - `ERROR-DEP-001`
- [Circular Dependency Error](01C_OPTIMIZATION_ERROR.md#72-circular-dependency-error) - `ERROR-CYCLE-001`

### Visualization
- [Dependency Graph Export](01C_OPTIMIZATION_ERROR.md#81-dependency-graph-export) - `VIZ-GRAPH-001`

### Naming & Conventions
- [Standard Terminology Mapping](01D_CONVENTIONS_TYPES.md#91-standard-terminology-mapping) - `NAMING-001`

### Application Patterns (21 patterns)
See [01E_APPLICATION_PATTERNS.md](01E_APPLICATION_PATTERNS.md) for comprehensive application-layer minimization patterns including:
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
Full example: see [CODE_EXAMPLES 01A §1.1 Basic Dependency Injection](01A_BASIC_USAGE.md#11-basic-dependency-injection)
```

Or with Example ID:

```markdown
See example `BASIC-DI-001` in CODE_EXAMPLES 01A
```

### Maintenance Rules

1. All code examples must be runnable
2. Every example includes complete type annotations
3. Every example has a corresponding test
4. When code changes, update all referencing documents
5. Keep Example IDs unique across all modules
6. Update version history in each affected module

---

## Document Navigation

- **Next**: [01A Basic Usage](01A_BASIC_USAGE.md)
- **Parent**: [Usage Guides Index](../README.md)

---

## Version History

| Version | Date | Changes |
| ------- | ---------- | ---------------------------------------------------------------------- |
| 2.0 | 2026-02-20 | Restructured into 6 focused modules for better maintainability |
| 1.5 | 2026-02-01 | Added Application-Layer Minimization Patterns (Section 11) |
| 1.4 | 2026-01-31 | Align hook examples with event envelope; rename dependency cycle error |
| 1.3 | 2026-01-26 | Replace print side effects with data-return patterns |
| 1.2 | 2026-01-26 | Normalize SystemSpec version + validation across spec examples |
| 1.0 | 2026-01-22 | Initial version, extracted from 00-05 docs |

---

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
