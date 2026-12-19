# Proposal: Answer the Review Findings on Positive Test Contracts

## Why

The independent review of the archived Change `positive-test-constraints` found six defects in the
tests and the shared helper it delivered: the catalog surface test filtered its equality to
module-defined names, so a re-export or `__all__` would pass; the probe scanner treated any
`.optional(...)` attribute call as a probe, so an unrelated third-party call raised; a duplicate
star import raised instead of resolving; the module-name helper chose the wrong root when an
ancestor directory was named `src`; the projection test kept its own copy of the module-name and
import-scan logic; and the archived design text listed only the functions a module defines while
describing the complete namespace equality. The owner's positive-contract rule requires the
accepted set to be stated completely and each helper to state what it accepts, so these are
corrected here.

## What Changes

- **Catalog namespace.** `test_optional_package_file_set_and_catalog_surface_are_closed` asserts
  the complete `sorted(vars(catalog))` namespace by equality, including imports, private state and
  dunder entries, like the other closed-namespace tests.
- **Probe scanner.** `registry_probe_sources` treats an attribute call as a probe only when its
  receiver resolves through the module's imports to a project module (`di_effect_*`). Star import
  sources are a set, so the same registry imported twice yields one candidate.
- **Module names and import scans.** `_module_name` in `tests/_factories.py` takes the last `src`
  or `tests` path component as the root. `imported_modules(path, prefix)` is the single absolute
  module import scanner, and the projection test calls it instead of keeping a second copy.
- **Archived design correction.** The `positive-test-constraints` design D2 says that the equality
  names the complete module namespace including imports and dunders, and that the listed names are
  the functions defined in each module.
- **Helper regressions.** New tests in `tests/unit/repository/test_factories.py` cover the path
  root, duplicate star imports, an unrelated attribute call, a project-module attribute probe and
  the shared import scan.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Tests only: `tests/_factories.py`,
  `tests/unit/di_effect_core/test_optional_dependency_catalog.py`,
  `tests/unit/di_effect_core/normalize/projection/test_mapping.py`,
  `tests/unit/repository/test_factories.py`, and one sentence of the archived
  `positive-test-constraints` design.
- No package source, configuration or public behaviour changes.
