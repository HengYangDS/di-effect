# Proposal: Tighten config-layout artifact literal coverage

______________________________________________________________________

## Why

`check_config_layout.py` already enforces governed artifact-path defaults for repo-local
surfaces, but the live OpenSpec contract does not explicitly pin the OpenSpec and collaboration
artifact families to their canonical defaults modules.

This branch only adds regression coverage around that existing policy surface. Recording the delta
keeps the proof contract explicit, satisfies the spec-delta gate, and prevents future drift between
checker behavior and the tracked requirement.

______________________________________________________________________

## What Changes

In scope:

- codify that `check_config_layout.py` MUST reject hard-coded OpenSpec, handoff, agentic,
  compliance, and maintenance artifact literals outside their canonical defaults modules
- land regression tests for those governed artifact-literal families without changing runtime
  policy semantics
- keep the current checker ownership and literal-policy tables intact

Out of scope:

- changing artifact-default ownership, directory layouts, or literal semantics for unrelated
  artifact families
- refactoring the checker into a different module boundary or introducing compatibility shims

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=artifact-path defaults governance explicitly covers OpenSpec and
  collaboration artifact literal families in `check_config_layout.py` and MUST exempt the canonical
  defaults modules themselves; facet:lifecycle=validation; facet:surface=policy,script;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`scripts/checks/check_config_layout.py`](../../../../scripts/checks/check_config_layout.py)
  - [`tests/unit/scripts/test_check_config_layout.py`](../../../../tests/unit/scripts/test_check_config_layout.py)
  - [`openspec/changes/archive/2026-03-30-tighten-config-layout-artifact-literal-coverage/`](./)

- Interfaces, migrations, or operational risks:

  - no runtime interface or artifact-layout change is intended; this change only locks the existing
    policy surface and its regression coverage into tracked OpenSpec history
