# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Module-Layout Governance Preserves Bootstrap Fidelity And Owner Boundaries

The module-layout governance toolchain MUST treat sanctioned Python bootstrap preambles as governed
setup rather than generic structure debt, MUST keep module-layout-governed Python files owned by
module-layout normalization, and MUST route proof-shared test support modules through a dedicated
support context that enforces public/private section placement.

#### Scenario: sanctioned wrapper bootstrap does not count as arbitrary import-order debt

- GIVEN a governed Python wrapper uses tracked bootstrap setup before importing repo-local runtime
  modules
- WHEN the module-layout proof gate evaluates import ordering or divider-required structure
- THEN sanctioned bootstrap bindings and bootstrap control flow MUST not count as generic non-import
  content sections
- AND the proof gate MUST continue to fail unrelated top-level logic that is not part of the
  sanctioned bootstrap pattern

#### Scenario: tests conftest keeps pytest-plugin bootstrap ownership

- GIVEN `tests/conftest.py` performs tracked repo bootstrap before loading pytest hook helpers
- WHEN module-layout proof evaluates that file
- THEN the file MUST resolve through the dedicated `pytest_plugin` context rather than the generic
  test or entrypoint contexts
- AND only schema-declared bootstrap calls for that file MAY execute at import time

#### Scenario: underscore test helpers use proof-shared support ownership

- GIVEN a governed Python file matches `tests/_*.py` or `tests/**/_*.py`
- WHEN module-layout proof resolves that file
- THEN the file MUST resolve through the dedicated `test_support` context rather than the generic
  `test` context
- AND public shared helper functions or classes MUST live in `Public API`
- AND `Private Helpers` MUST remain private-only for that file

#### Scenario: test package boundaries outrank underscore support targeting

- GIVEN a governed Python file matches `tests/**/__init__.py`
- WHEN module-layout proof resolves that file
- THEN the file MUST resolve through `package_boundary`
- AND underscore support targeting MUST NOT turn package boundaries into executable test support
  modules

#### Scenario: test-support rebuilds remain formatter-stable

- GIVEN a governed test-support module has formatter-owned import groups or adjacent top-level
  public helpers
- WHEN module-layout normalization scaffolds or rebuilds that file from AST structure
- THEN the rendered output MUST preserve formatter-stable import group gaps
- AND top-level definitions MUST keep formatter-stable spacing
- AND a subsequent module-layout rebuild dry run MUST report no canonical text drift

#### Scenario: module-layout policy changes force full layout proof

- GIVEN a changed-only policy run includes a module-layout schema or module-layout tooling change
- WHEN policy step context builds layout commands
- THEN module-layout proof MUST run with full-scan semantics
- AND governed-python and python-blank-lines layout checks MUST also run without changed-only
  scoping

#### Scenario: package-owned CLI modules do not inherit library helper semantics

- GIVEN a governed package-owned command module lives under `packages/**/repo/**/cli/**`
- WHEN module-layout proof evaluates a path that matches the tracked command-surface target set
- THEN the file MUST resolve through the dedicated `package_cli` context rather than the generic
  library context
- AND entrypoint-style CLI/Main/Entrypoint section rules MUST still apply for that context
- AND tracked library-like exceptions in the same tree MAY remain on the library path

#### Scenario: section scaffolding does not inject generic blocks into governed Python modules

- GIVEN

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/scaffold/section_headers.py
  ```

  is asked to process a Python file already governed by module-layout policy

- WHEN the tool dispatches normalization ownership
- THEN it MUST route that file to module-layout normalization instead of generic section-governance
  bootstrap section injection
- AND non-module-layout text files MAY still use the generic section-governance path

#### Scenario: normalization scaffolding honors path-specific bootstrap allowances

- GIVEN a governed Python file matches tracked `top_level_call_exceptions` for module-layout policy
- WHEN module-layout normalization scaffolds or rebuilds that file from AST structure
- THEN path-declared bootstrap calls MUST stay in the canonical `Bootstrap` section
- AND those calls MUST NOT be downgraded into generic `Types and Constants` or `Config` sections
