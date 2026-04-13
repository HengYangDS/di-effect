# Proposal: Bind OpenSpec Requirements to Sub-capabilities

______________________________________________________________________

## Why

The repository already routes active proposals through canonical sub-capabilities, and each live capability publishes a boundary registry in `design.md`. That is necessary, but it is not sufficient: the live current-truth requirements themselves still do not declare which sub-capability owns each requirement block.

As a result, MECE currently depends on proposal-time routing and human memory more than on current truth. When one top-level capability contains requirements from multiple sub-capabilities, capability-level `via=` metadata cannot fully prove requirement ownership. The repository needs requirement-level ownership in live and delta specs so dynamic change load stays auditable, machine-checkable, and aligned with the existing taxonomy.

______________________________________________________________________

## What Changes

In scope:

- require each live OpenSpec requirement block to declare exactly one canonical `Sub-capability` owner;
- require added or modified delta requirement blocks to carry the same ownership metadata;
- extend existing taxonomy and spec validation to parse and validate requirement ownership against the live boundary registry;
- update templates, guidance, and current-truth spec files so the contract is explicit and immediately usable.

Out of scope:

- creating new top-level capabilities or changing the current four-capability split;
- introducing a second taxonomy registry beside live capability `design.md` files;
- solving AGENTS or backend-wrapper entrypoint generation in this change.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `governance`: primary invariant=current truth must bind every live requirement to exactly one canonical sub-capability owner so taxonomy stays MECE beyond proposal-time routing; via=taxonomy-governance; change=add requirement-level ownership metadata and document how it complements capability-level proposal routing
- `quality`: primary invariant=repo OpenSpec validation must fail missing, stale, cross-capability, or ambiguous requirement ownership metadata in live and delta specs; via=openspec-validation; change=extend existing checks and templates to enforce the requirement-level ownership contract

______________________________________________________________________

## Impact

- Affected code/tests:

  - [openspec/specs/](../../../specs)
  - [openspec/schemas/di-effect-spec-driven/templates/spec.md](../../../schemas/di-effect-spec-driven/templates/spec.md)
  - [openspec/specs/template.md](../../../specs/template.md)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_taxonomy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_taxonomy.py)
  - [scripts/checks/check_spec_deltas.py](../../../../scripts/checks/check_spec_deltas.py)
  - [tests/unit/di_effect_tooling/](../../../../tests/unit/di_effect_tooling)
  - [tests/unit/scripts/](../../../../tests/unit/scripts)

- Interfaces, migrations, or operational risks:

  - existing live specs must be backfilled with canonical ownership metadata in one coherent pass or validation will intentionally fail;
  - the repository keeps official OpenSpec lifecycle semantics unchanged, but repo-local spec authoring becomes stricter because ownership metadata is now part of the current-truth contract.
