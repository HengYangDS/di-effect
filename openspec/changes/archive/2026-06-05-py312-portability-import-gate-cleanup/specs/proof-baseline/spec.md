## MODIFIED Requirements

### Requirement: Python Runtime Import Governance Retires Foundation Wrappers

Repo-local Python runtime proof gates MUST reject the retired `di_effect_foundation` namespace and
MUST allow Python 3.12 stdlib APIs and explicitly declared third-party dependencies to be imported
directly by their owning packages.

#### Scenario: retired typing backport imports fail closed

- GIVEN a governed Python source imports `typing_extensions`
- WHEN the portability import proof gate evaluates governed Python sources
- THEN the proof baseline MUST fail that source
- AND declaring a `typing-extensions` dependency MUST NOT make the import acceptable
- AND future typing-backport use MUST require a new governed policy contract before active code may
  import it

#### Scenario: portability import gate uses current epoch naming

- GIVEN policy automation routes the active Python import proof gate
- WHEN step labels, cache environment variables, and target-scope helpers are evaluated
- THEN they MUST use portability-import naming
- AND they MUST NOT expose active `compat_import` or `DI_EFFECT_COMPAT_IMPORTS_CACHE` surfaces
