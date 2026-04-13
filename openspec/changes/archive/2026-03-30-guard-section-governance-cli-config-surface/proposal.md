# Proposal: Guard section-governance CLI config surface

______________________________________________________________________

## Why

`scripts/checks/check_section_governance.py` reuses the shared CLI config adapter so proof lanes
and direct operators get one stable runtime-config surface. That contract broke when the script
also claimed `--config` for its section-governance policy path. The duplicate flag produced warning
noise during `--help` rendering and made the CLI surface ambiguous for humans and agents.

The fix is a proof-lane contract adjustment, not a policy-rule change. The script must keep the
shared `--config` meaning intact and move its business-specific policy path onto a distinct flag.

______________________________________________________________________

## What Changes

In scope:

- keep the shared CLI runtime-config flag on `--config`
- expose the section-governance policy file through a distinct `--policy-config` flag
- add regression coverage that proves `--help` stays warning-free and keeps both config surfaces
- record the proof-lane CLI surface invariant in OpenSpec so future edits do not reintroduce the
  collision

Out of scope:

- changing section-governance rule semantics, candidate selection, or exception handling
- renaming other proof-lane script flags that do not collide with shared CLI framework options

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=proof-lane check entrypoints that reuse the shared CLI config
  adapter MUST keep script-local policy config flags distinct from the shared `--config` surface so
  help rendering and policy-lane composition stay warning-free and unambiguous;
  facet:lifecycle=validation,runtime; facet:surface=cli; facet:consumer=human,agent;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `scripts/checks/check_section_governance.py`
  - `tests/unit/scripts/test_check_section_governance.py`
  - `openspec/changes/guard-section-governance-cli-config-surface/`

- Interfaces, migrations, or operational risks:

  - direct callers that previously passed the section-governance policy path via `--config` must
    use `--policy-config`, while the shared CLI runtime-config meaning of `--config` remains
    unchanged
