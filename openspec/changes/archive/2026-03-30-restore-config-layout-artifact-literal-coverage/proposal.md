# Proposal: Restore config-layout artifact literal coverage

______________________________________________________________________

## Why

The live `proof-baseline` spec already says `check_config_layout.py` must govern OpenSpec and collaboration artifact literal families through shared defaults modules. The primary branch currently lacks the targeted regression tests that prove those scenarios because the proof-only residue stayed in a global stash instead of landing on a task branch.

This change restores that missing proof surface without changing checker semantics, ownership, or artifact layouts. The goal is to close the stash residue with an auditable OpenSpec delta and a small dedicated test module.

______________________________________________________________________

## What Changes

In scope:

- restore targeted regression tests for OpenSpec, handoff, agentic, compliance, and maintenance artifact literal families in `check_config_layout.py`
- keep the restored tests in a dedicated module so config-layout proof stays focused and below test-size guardrails
- record the proof-surface recovery in an active OpenSpec change routed to `proof-baseline`

Out of scope:

- changing `check_config_layout.py` runtime policy or artifact-default ownership
- replaying unrelated stash content or reintroducing archived doc drift
- introducing shims, re-exports, or new artifact-default modules

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=targeted regression coverage MUST prove the live OpenSpec and collaboration artifact-literal governance enforced by `check_config_layout.py`

If one work item spans multiple independent live capability invariants, split it into separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`tests/unit/scripts/test_check_config_layout_artifact_literals.py`](../../../../tests/unit/scripts/test_check_config_layout_artifact_literals.py)
  - [`openspec/changes/archive/2026-03-30-restore-config-layout-artifact-literal-coverage/`](./)

- Interfaces, migrations, or operational risks:

  - no runtime interface or policy change is intended; this change only restores missing regression evidence for already-live proof-baseline behavior
