# Proposal: Tighten proof hygiene surfaces

______________________________________________________________________

## Why

The repository already enforces proof and documentation governance through pre-commit, policy, and
generated inventory surfaces, but several tracked files were still carrying repeatable hygiene
drift:

- markdown formatting still left redundant blank-line residue outside frontmatter and fenced blocks
- quality tooling inventory generation needed package-owned helper modules instead of layered
  script wrappers or re-export surfaces
- multiple governed docs still referenced canonical SSOT surfaces as raw text instead of stable
  links, which made repeated hygiene refreshes keep touching the same files

These are not feature changes, but they are still proof-baseline regressions because the repository
should store the canonical post-hygiene form once, not keep re-fixing the same residue.

______________________________________________________________________

## What Changes

In scope:

- normalize redundant markdown blank lines after mdformat while preserving frontmatter, fenced code
  blocks, and adjacent list-item semantics
- keep quality inventory helper reuse on package-owned inventory modules while preserving the
  generated inventory projection and coverage totals
- refresh governed docs and generated proof views so canonical SSOT references resolve as tracked
  links instead of ambiguous raw surface mentions
- add or update regression coverage for markdown normalization and quality inventory behavior

Out of scope:

- changing proof-lane ordering or hosted CI stage semantics
- introducing a new documentation ownership model beyond current SSOT surfaces
- changing public runtime APIs outside hygiene and inventory-generation behavior

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=proof hygiene surfaces converge to a stable stored form for markdown
  spacing, generated quality inventory coverage, and private helper boundaries so repeated proof
  runs do not keep rewriting the same residue; facet:lifecycle=validation,maintenance;
  facet:surface=markdown,generated-view,script; facet:authority=repo-local
- `document-lifecycle`: change=governed docs may refresh canonical SSOT references into stable
  tracked links without changing the authored meaning of the underlying guidance;
  facet:lifecycle=maintenance; facet:surface=markdown; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/docs/mdformat.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/docs/mdformat.py)
  - [`scripts/generate/generate_quality_tool_inventory.py`](../../../../scripts/generate/generate_quality_tool_inventory.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_common.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_common.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_lint_configs.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_lint_configs.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_script_coverage.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_script_coverage.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_tool_stacks.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_tool_stacks.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_markdown.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_markdown.py)
  - [`tests/unit/scripts/test_run_markdown_format.py`](../../../../tests/unit/scripts/test_run_markdown_format.py)
  - `tests/unit/scripts/test_external_quality_tools.py`
  - [`docs/_generated/quality_tooling_inventory.md`](../../../../docs/_generated/quality_tooling_inventory.md)

- Interfaces, migrations, or operational risks:

  - behavior remains repo-local and backward compatible; the change tightens canonical stored form
    rather than widening runtime semantics
  - governed docs will show stable SSOT links after the refresh; no consumer migration is required
