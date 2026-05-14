---
Status: stable
Date: 2026-05-14
---

# Type System Implementation Guide

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)
- **Back**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)

## Type System Implementation Guide

### Overview

This guide covers the implementation of centralized type variable management
([ADR-009](../../adr/accepted/adr-009-type-variable-management.md)).

**Goals**:

- Centralize all TypeVar definitions in
  [`types.py`](../../../packages/di-effect-core/src/di_effect_core/types.py)
- Eliminate scattered local TypeVar definitions
- Ensure type consistency across modules
- Enable automated lint checks

#### Creating [`types.py`](../../../packages/di-effect-core/src/di_effect_core/types.py) Core File

```python
## packages/di-effect-core/src/di_effect_core/types.py
"""
Centralized type variable definitions for di-effect-core.

This module is the SSOT for all TypeVars used in the framework.
Do not define TypeVars elsewhere; import from here.

ADR Reference: ADR-009 Type Variable Management
"""

from typing import TypeVar, Callable

## ============================================================
## Core Type Variables
## ============================================================

## Result type parameters
T = TypeVar("T")  # Success value type
T_co = TypeVar("T_co", covariant=True)  # Covariant success type
E = TypeVar("E", bound=Exception)  # Error type (bound to Exception)
E_co = TypeVar("E_co", bound=Exception, covariant=True)  # Covariant error type

## Effect type parameters
R = TypeVar("R")  # dependency/context type
R_contra = TypeVar("R_contra", contravariant=True)  # Contravariant environment

## DI type parameters
D = TypeVar("D")  # Dependency type
D_co = TypeVar("D_co", covariant=True)  # Covariant dependency type

## Generic utility types
K = TypeVar("K")  # Key type
V = TypeVar("V")  # Value type
V_co = TypeVar("V_co", covariant=True)  # Covariant value type

## Callable type parameters
P = TypeVar("P")  # Parameter type
U = TypeVar("U")  # Return/output type

## ============================================================
## Type Aliases (for complex signatures)
## ============================================================

## Factory function type
Factory = Callable[[], T]

## ============================================================
## Export list (explicit public API)
## ============================================================

__all__ = [
    # Core types
    "T",
    "T_co",
    "E",
    "E_co",
    # Effect types
    "R",
    "R_contra",
    # DI types
    "D",
    "D_co",
    # Utility types
    "K",
    "V",
    "V_co",
    # Callable types
    "P",
    "U",
    # Aliases
    "Factory",
]
```

#### Implementation Checklist

Status note (2026-01-28): core
[TypeVar registry](../../../packages/di-effect-core/src/di_effect_core/types.py) is implemented;
tooling tasks are optional and may be added in a follow-up change.

- [OK] Create [`packages/di-effect-core/src/di_effect_core/types.py`][ref-1] with canonical TypeVars
  (R/E/T/K/etc)
- [OK] Add `__all__` export list
- [OK] Migrate canonical TypeVar definitions into
  [`types.py`](../../../packages/di-effect-core/src/di_effect_core/types.py)
- [OK] Update imports in core modules to use canonical TypeVars
- [OK] Add pre-commit hook
- [OK] Add CI check
- [ ] Run [RUN-90](../../guides/reference/runbook-registry.md#code-quality-local) and fix any issues
- [OK] Update documentation

#### FAQ

**Q: Why centralize TypeVars?** A: Scattered definitions lead to inconsistency (e.g., `T` with
different bounds in different modules), naming conflicts, and harder refactoring. Centralization
ensures SSOT.

**Q: What about third-party TypeVars?** A: Only centralize framework-defined TypeVars. Third-party
types (e.g., from typing_extensions) are imported as-is.

**Q: Can I add new TypeVars?** A: Yes, add them to
[`types.py`](../../../packages/di-effect-core/src/di_effect_core/types.py) with documentation.
Follow the naming convention and update `__all__`.

---

## Summary

The historical Phase 4 plan described production readiness in terms of:

- **Observability**: OpenTelemetry integration for production monitoring (extension-only)
- **Documentation**: Comprehensive API reference, examples, and guides
- **Performance**: Final profiling and optimization
- **Quality gates**: All phases validated against acceptance criteria
- **Release ready**: Framework ready for production deployment

Use this list as provenance for production-readiness concerns; current release status belongs in the
release and planning surfaces.

### End of Phase 4 Implementation Guide

[ref-1]: ../../../packages/di-effect-core/src/di_effect_core/types.py
