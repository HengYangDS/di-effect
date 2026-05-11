# Delta for package-isolation

---

## ADDED Requirements

### Requirement: Declaration-Only Package Roots Use Concrete Import Callers

Active documentation examples and tests MUST import public symbols from the concrete module declared
by the public import contract when the package root is declaration-only.

#### Scenario: computation examples use the concrete module

- GIVEN `di_effect_core.computation` is a declaration-only package root
- WHEN docs or tests import `Computation`
- THEN they MUST import it from `di_effect_core.computation.core`
- AND the repository MUST NOT add a package-root alias to preserve the old import shape
