# Proposal: Bind IR Governance To The Contract The Platform Declares

## Why

`openspec/specs/ir-governance/spec.md` states five requirements over seven scenarios, and none is
bound: no scenario carries an `- Acceptance:` line, and `ir-governance` is not in `BOUND`. Four
requirements are exercised by code that exists today — the quant target architecture contract in
`packages/di-effect-data/src/di_effect_data/platform/target_architecture.py`, and the canonical IR
serializer and content-addressed store in `packages/di-effect-data/src/di_effect_data/ir/storage/` —
but no test exercises the failure paths the scenarios name: a non-Substrait logical query artifact, a
non-native warehouse execution artifact, a contract missing an execution artifact kind, a membrane
that states only part of its record. The key-order digest rule has no test at all: the existing
determinism test writes one payload twice and never varies insertion order.

Two clauses cannot be bound as written.

"No Wrapper Empire Around Selected Frameworks" states a judgment — repo code "MUST NOT recreate the
upstream tool's generic platform mechanism as a competing local framework" — that no test can
falsify. The part that can be enforced, a repo-owned function may not be a second passthrough that
only forwards its parameters, is already one bound requirement of `layer-direction` (`Governed
Runtime Capabilities Use Canonical Owners Directly`, bound by `test_a_forwarding_wrapper_is_reported`).
Keeping it here would be a second source of one fact.

"Explicit Execution IR Stack" requires runtime-ready artifacts to remain downstream from semantic IR.
The repository declares the seven execution artifact kinds on its target contract and produces no
such artifact; the scenario's downstream clause describes a target property, not something this
repository does.

## What Changes

The capability goes from five requirements and seven scenarios to four and six, and every remaining
scenario is bound.

- **REMOVE** "No Wrapper Empire Around Selected Frameworks", with a migration note naming
  `layer-direction` as the mechanism's owner.
- **MODIFY** "Explicit Execution IR Stack": the requirement and its scenario are rewritten to the
  property the repository proves — the seven kinds in order, a missing one reported, and the kinds
  carried beside the logical query boundary in one projection.
- The other three requirements keep their text; their scenarios gain `- Acceptance:` lines.
- **ADD** tests that falsify the clauses no test reached:
  - `tests/unit/di_effect_data/platform/test_target_architecture.py`: the seven kinds are exactly
    declared; a missing kind is reported; a non-Substrait logical artifact is reported; a non-native
    warehouse execution artifact is reported; every membrane states its full record.
  - `tests/unit/di_effect_data/ir/test_pipeline_ir.py`: nested key insertion order does not change
    the digest.
- Add `ir-governance` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ir-governance`: one requirement is removed with its migration to `layer-direction`; three keep
  their text while gaining acceptance lines; the execution-IR requirement and its scenario are
  rewritten to the contract property the repository proves.

## Impact

- `openspec/specs/ir-governance/spec.md`: one requirement removed, one scenario rewritten, six
  acceptance lines added.
- `tests/unit/di_effect_data/platform/test_target_architecture.py`: five tests added; none changed.
- `tests/unit/di_effect_data/ir/test_pipeline_ir.py`: one test added; none changed.
- `tests/unit/repository/test_spec_acceptance.py`: one entry added to `BOUND`.

Out of scope: generating runtime-ready execution artifacts, judging whether an integration is a
shadow framework, and changing any value the target contract declares today.
