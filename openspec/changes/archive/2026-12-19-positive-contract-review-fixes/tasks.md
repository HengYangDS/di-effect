# Tasks

## 1. Shared test helpers

- [x] 1.1 In `tests/_factories.py`, resolve `_module_name` after the last `src` or `tests`
      component, keep star import sources in a set, and resolve an attribute probe call's receiver
      through the module's imports. Done when a path under an ancestor `src`, a duplicated star
      import and a non-project `.optional(...)` call all resolve as the design states.
- [x] 1.2 Add `imported_modules(path, prefix)` to `tests/_factories.py` and replace the
      `_module_name` and `_imported_modules` copies in
      `tests/unit/di_effect_core/normalize/projection/test_mapping.py` with a call to it. Done
      when the projection test passes and no copy remains in that test module.

## 2. Catalog namespace and archived design

- [x] 2.1 Assert `sorted(vars(catalog))` by equality in
      `tests/unit/di_effect_core/test_optional_dependency_catalog.py`, including imports, private
      state and dunder entries. Done when the test fails if the catalog binds one extra name.
- [x] 2.2 Correct the D2 sentence in
      `openspec/changes/archive/2026-12-19-positive-test-constraints/design.md` so it says the
      equality includes imports and dunder entries and the listed names are the functions defined
      in each module. Done when the sentence matches the tests.

## 3. Helper regressions

- [x] 3.1 Add `tests/unit/repository/test_factories.py` covering an ancestor `src` path, a
      duplicated star import, an unrelated attribute call, a project-module attribute probe and
      `imported_modules` on a relative import. Done when the focused tests and Ruff pass.
