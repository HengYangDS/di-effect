# Proposal: Stabilize quality inventory runtime

______________________________________________________________________

## Why

The hosted-CI validation work moved quality inventory analysis and Markdown rendering into
`di_effect_tooling.repo`, and the generator started importing those package-layer helpers.
The tracked branch landed the script-side rewiring without landing a complete tracked helper
module set or a load path that guarantees checkout sources win over older host installs.
That left `generate_quality_tool_inventory` and the compatibility wrappers vulnerable to
`ModuleNotFoundError` in direct `python scripts/...` execution and in test processes that had
already imported a non-checkout `di_effect_tooling` package.

The invariant is small but strict: quality inventory runtime must depend only on tracked
source-tree helpers, and the affected entrypoints must resolve those helpers deterministically
without requiring an editable reinstall.

______________________________________________________________________

## What Changes

In scope:

- track the missing `di_effect_tooling.repo.quality_tool_inventory_*` helper modules required by
  the quality inventory generator and wrappers
- bootstrap repo root and package `src` paths before the affected entrypoints import repo-local
  quality inventory helpers
- extend already-loaded package search paths so checkout-local helper modules remain importable
  even when the host process already loaded an older installed `di_effect_tooling`
- validate direct script help, check mode, generation mode, and targeted unit coverage for the
  repaired runtime chain

Out of scope:

- rewriting every repository script to use the same early bootstrap pattern
- changing the quality inventory report schema, semantics, or Markdown layout
- changing hosted-CI validator behavior beyond restoring the broken quality inventory runtime path

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-boundary-loading`: change=quality inventory entrypoints MUST bootstrap tracked repo
  package sources before importing repo-local helper modules, and they MUST remain importable even
  when an older installed `di_effect_tooling` package is already present in the host process;
  facet:lifecycle=runtime,validation; facet:surface=cli; facet:execution=host;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`scripts/generate/generate_quality_tool_inventory.py`](../../../../scripts/generate/generate_quality_tool_inventory.py)
  - [`scripts/generate/_quality_tool_inventory_runtime.py`](../../../../scripts/generate/_quality_tool_inventory_runtime.py)
  - `scripts/quality_tool_inventory_analysis.py`
  - `scripts/quality_tool_inventory_markdown.py`
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_common.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_common.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_lint_configs.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_lint_configs.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_markdown.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_markdown.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_script_coverage.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_script_coverage.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_tool_stacks.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_tool_stacks.py)
  - [`tests/unit/scripts/test_generate_quality_tool_inventory.py`](../../../../tests/unit/scripts/test_generate_quality_tool_inventory.py)
  - [`tests/unit/scripts/test_script_entrypoint_bootstrap.py`](../../../../tests/unit/scripts/test_script_entrypoint_bootstrap.py)
  - [`openspec/changes/archive/2026-03-29-stabilize-quality-inventory-runtime/`](./)

- Interfaces, migrations, or operational risks:

  - restores direct script compatibility without requiring contributors to reinstall
    `di_effect_tooling`
  - keeps the package-layer helper modules as the canonical implementation surface and leaves
    `scripts._shared` retired
