# Proposal: Cover Quality Inventory Run Surfaces

______________________________________________________________________

## Why

The quality tooling inventory currently under-models canonical script entry surfaces. In the live
repository, hosted CI templates execute `scripts.run.run_mcp_smoke`, and the runbook registry
publishes `scripts.run.run_youtrack_admin_recovery` as a canonical operator command, but the
inventory coverage model only counts policy, pre-commit, justfile, git hooks, governance-kernel
expansion, and compatibility wrappers.

That mismatch keeps `check_quality_tooling_inventory` failing even though the repository already
routes both scripts through governed entry surfaces. The result is worse than a noisy report: it
pushes maintainers toward exception stock instead of fixing the actual coverage model.

______________________________________________________________________

## What Changes

In scope:

- Treat tracked CI template commands as canonical direct-coverage surfaces for quality inventory
  script coverage.
- Treat the runbook registry CLI inventory block as a canonical direct-coverage surface for manual
  operator entrypoints.
- Reuse shared parsing/loading helpers instead of duplicating markdown-table logic in unrelated
  modules.
- Regenerate quality tooling inventory artifacts and update regression coverage around the new
  surfaces.

Out of scope:

- Counting arbitrary prose docs, tool READMEs, or free-form markdown mentions as script coverage.
- Changing hosted CI behavior, YouTrack recovery behavior, or tool-stack runtime semantics.
- Adding new uncovered-run allowlists or threshold waivers to paper over the current mismatch.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=quality inventory coverage must resolve through canonical CI and runbook entry surfaces instead of policy/justfile-only modeling

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_script_coverage.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runbook_registry_inventory.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/runbook.py`
  - `scripts/sync/sync_cli_inventory.py`
  - `tests/unit/scripts/test_generate_quality_tool_inventory.py`
  - `tests/unit/scripts/test_sync_cli_inventory.py`
  - `docs/_generated/quality_tooling_inventory.md`
  - `var/reports/quality/quality_tooling_inventory.json`

- Interfaces, migrations, or operational risks:

  - The runbook parser must stay scoped to the curated CLI inventory block so prose docs do not
    become accidental coverage evidence.
  - CI template coverage must resolve from the tracked template sources rather than ad hoc rendered
    YAML copies.
