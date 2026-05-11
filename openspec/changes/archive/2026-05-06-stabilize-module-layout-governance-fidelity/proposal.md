# Proposal: stabilize-module-layout-governance-fidelity

---

## Why

`task/kernel-convergence` triggers a large cluster of module-layout failures that are not all the
same class of problem. Some findings are real structure debt, but a meaningful slice comes from
governance drift: historical section names still exist in live Python modules, sanctioned wrapper
bootstrap preambles are treated like arbitrary top-level code, and the generic
`scaffold_section_headers` workflow can inject section blocks into Python files without using the
module-layout schema.

That combination makes targeted family-expansion scans noisy in exactly the wrong way. The proof
lane should still surface real module debt, but it should stop misclassifying sanctioned bootstrap
setup and stop writing new invalid section blocks into governed Python modules.

---

## What Changes

In scope:

- Align module-layout schema aliases and path exceptions with the live Python wrapper/bootstrap
  patterns used in this repository.
- Make module-layout import/divider checks treat sanctioned bootstrap preambles as governed setup
  instead of generic structure debt.
- Classify `tests/conftest.py` through a dedicated `pytest_plugin` context instead of forcing
  entrypoint semantics onto pytest hooks and fixtures.
- Add a dedicated `package_cli` context for package-owned command surfaces under
  `packages/**/repo/**/cli/**`, while keeping library-like CLI runtimes on the library path.
- Normalize the current package-owned command facades to that context so Typer bindings live under
  `CLI` and `__main__` guards live under `Entrypoint` instead of being left as residual false
  library-shaped layouts.
- Route

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/scaffold/section_headers.py
  ```

  to module-layout normalization for governed Python files while keeping section-governance for
  other non-Markdown text surfaces.

- Converge the `packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/**`
  execution family and its focused unit tests from flat root modules into semantic subpackages so
  the proof lane reports real remaining hotspots instead of one oversized mixed-responsibility
  surface.
- Add focused regression tests and a proof-baseline delta for the new guardrails.

Out of scope:

- Mass-refactoring every remaining real module-layout issue in `kernel-convergence` outside the
  targeted proof-lane families.
- Relaxing split-trigger, size-threshold, or namespace-family enforcement.
- Refreshing the module-layout baseline to hide unresolved structure debt.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=module-layout-governance-fidelity; reuse=extend; change=module-layout
  proof and Python section scaffolding recognize sanctioned bootstrap preambles, historical alias
  headers, `tests/conftest.py` pytest-plugin ownership, and package-owned CLI context targeting so
  targeted scans fail only real structure debt instead of governance-tool drift;
  facet:lifecycle=authoring,validation; facet:surface=cli,docs,schema; facet:consumer=human,agent;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `rules/lint/module_layout.schema.json`
  - [`rules/guidelines/context_rationale.md`][ref-1]
  - `docs/guides/reference/developer-cheatsheet.md`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/rules/support/ast_nodes.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/rules/support/bootstrap.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/rules/support/sections.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/rules/sections/dividers.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/rules/execution/entrypoints.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/rules/documentation/docstrings.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/rules/surfaces/imports.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/rules/surfaces/definitions.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/rules/surfaces/thresholds.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/checker.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/policy/backends.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/policy/coverage.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/sources/inventory.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/run.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmarks.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/changed/cli/run.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/cli/run.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/mutation.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/suite/runtime/options.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/tests/suite/artifacts/reporting.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/tests/suite/runtime/registry.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/changed/runtime.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/changed/selection.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/changed/package_targets.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/changed/surface_targets.py`

- `packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/discovery.py`
- `packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/execution.py`

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/scaffold/section_headers.py
    ```

  - `docs/guides/reference/runbook-registry.md`
  - `docs/guides/reference/ide-tooling.md`
  - `docs/guides/reference/repo-governance-operating-model-appendices-core-surfaces.md`
  - `docs/_generated/quality_tooling_inventory.md`
  - `tests/unit/di_effect_tooling/repo/module_layout/rules/test_surface.py`
  - `tests/unit/di_effect_tooling/repo/module_layout/rules/test_dividers.py`
  - `tests/unit/di_effect_tooling/repo/module_layout/rules/test_entrypoints.py`
  - `tests/unit/di_effect_tooling/repo/module_layout/test_policy.py`
  - `tests/unit/di_effect_tooling/repo/quality_tool_inventory/test_coverage_policy.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/test_text_boundary_usage_collection_rules.py
    ```

  - `tests/unit/di_effect_tooling/repo/layout/test_githooks.py`
  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/suite/test_runner.py
    ```

  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/suite/test_runtime_env.py
    ```

  - `tests/unit/di_effect_tooling/tests/changed/entrypoints/test_command_kernel.py`
  - `tests/unit/di_effect_tooling/tests/changed/selection/test_command_surfaces.py`
  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/changed/selection/run/test_surfaces.py
    ```

  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/changed/selection/packages/test_surfaces.py
    ```

  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/changed/selection/githooks/test_entrypoints.py
    ```

  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/changed/selection/githooks/test_shared_modules.py
    ```

  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/changed/selection/githooks/test_regressions.py
    ```

  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/changed/runtime/test_execution.py
    ```

  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/changed/_support.py
    ```

  - `tests/unit/di_effect_tooling/tests/matrix/cli/test_run.py`
  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/matrix/test_discovery.py
    ```

  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/matrix/test_execution.py
    ```

  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/matrix/test_runtime_env.py
    ```

  - `tests/unit/di_effect_tooling/tests/cli/test_benchmarks_command_kernel.py`
  - `tests/unit/di_effect_tooling/tests/cli/test_mutation_command_kernel.py`
  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/scaffold/section_headers/test_runtime.py
    ```

  - Path:

    ```text
    openspec/changes/stabilize-module-layout-governance-fidelity/specs/proof-baseline/spec.md
    ```

  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - Targeted module-layout scans will remain strict, but wrapper/bootstrap false positives should
    drop and leave the remaining failures as real module debt.
  - Operators using `scaffold_section_headers` on governed Python files will now hit the
    module-layout normalizer path instead of generic section-governance block injection.
  - Package-owned CLI modules that were previously misaligned with the new context contract must now
    converge on explicit `CLI` / `Main` / `Entrypoint` sectioning instead of relying on retired
    library-style layout residue.

[ref-1]: ../../../rules/guidelines/context_rationale.md
