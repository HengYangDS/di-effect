# Proposal: Cover Quality Inventory Run Surfaces

---

## Why

The quality tooling inventory under-models canonical script entry surfaces. In the live repository,
hosted CI templates execute `scripts.run.runtime.mcp.smoke`, and the runbook registry publishes
`the YouTrack admin recovery command surface` as a canonical operator command, but the inventory
coverage model only counts policy, pre-commit, justfile, git hooks, governance-kernel expansion, and
compatibility wrappers.

That mismatch keeps `check_quality_tooling_inventory` failing even though the repository already
routes both scripts through governed entry surfaces. The result is worse than a noisy report: it
pushes maintainers toward exception stock instead of fixing the actual coverage model.

---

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

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=quality inventory coverage must resolve through canonical CI and runbook
  entry surfaces instead of policy/justfile-only modeling

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/runtime/script_coverage.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runbook_registry_inventory.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/runbook.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/cli/runbook_inventory.py
    ```

  - `tests/unit/di_effect_tooling/repo/quality_tool_inventory/cli/test_generate.py`
  - `tests/unit/di_effect_tooling/test_cli_inventory.py`
  - `docs/_generated/quality_tooling_inventory.md`
  - `var/reports/quality/quality_tooling_inventory.json`

- Interfaces, migrations, or operational risks:

  - The runbook parser must stay scoped to the curated CLI inventory block so prose docs do not
    become accidental coverage evidence.
  - CI template coverage must resolve from the tracked template sources rather than ad hoc rendered
    YAML copies.
