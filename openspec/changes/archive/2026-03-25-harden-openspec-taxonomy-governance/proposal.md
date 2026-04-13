# Proposal: Harden OpenSpec Taxonomy Governance

______________________________________________________________________

## Why

The repository already documents a two-level OpenSpec taxonomy, but the current contract
still leaves too much room for drift. Active proposals can name any `via=` label without
proving it exists in the live taxonomy, and live boundary docs are treated as optional
guidance instead of a machine-checked routing registry. Under ongoing change load, that
is not strong enough to keep the system MECE.

This change needs to make the existing taxonomy contract executable rather than adding a
parallel registry. The live capability `design.md` files should become the checked
boundary surface, proposals should route through those live registries, and validation
should fail when sub-capability ownership becomes ambiguous or stale.

______________________________________________________________________

## What Changes

In scope:

- Strengthen live taxonomy governance so every modified requirement routes through a registered live sub-capability.
- Treat live capability boundary docs as machine-checked routing registries with required sections and globally unique sub-capability names.
- Extend repo-local OpenSpec validation so active proposal `via=` labels and live boundary registries are checked end-to-end.
- Update OpenSpec authoring guidance so future changes split by primary invariant instead of collapsing unrelated work.

Out of scope:

- Introducing `active/` or `archive/` subtrees under `openspec/specs/`.
- Replacing official OpenSpec CLI lifecycle commands with a repo-local workflow.
- Creating a second taxonomy registry file that duplicates the live capability boundary docs.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `governance`: primary invariant=live capability taxonomy must remain MECE by routing every requirement through a registered sub-capability and explicit split or merge criteria; via=taxonomy-governance; change=require machine-checkable live boundary registries and change splitting when work spans multiple primary invariants.
- `quality`: primary invariant=repo-local OpenSpec validation must prove taxonomy contracts instead of only checking metadata presence; via=openspec-validation; change=validate live sub-capability registries, global uniqueness, and active proposal `via=` references against current-truth boundary docs.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [openspec/specs/README.md](../../../specs/README.md)
  - [OpenSpec governance-oriented spec group](../../../specs/README.md#governance-oriented)
  - supporting capability boundary docs under [openspec/specs/](../../../specs)
  - [OpenSpec quality-oriented spec group](../../../specs/README.md#quality-oriented)
  - [openspec/schemas/di-effect-spec-driven/templates/proposal.md](../../../schemas/di-effect-spec-driven/templates/proposal.md)
  - [openspec/config.yaml](../../../config.yaml)
  - [scripts/checks/check_openspec_change_completeness.py](../../../../scripts/checks/check_openspec_change_completeness.py)
  - [scripts/checks/check_spec_deltas.py](../../../../scripts/checks/check_spec_deltas.py)
  - [tests/unit/scripts/test_check_openspec_change_completeness.py](../../../../tests/unit/scripts/test_check_openspec_change_completeness.py)
  - [tests/unit/scripts/test_check_spec_deltas.py](../../../../tests/unit/scripts/test_check_spec_deltas.py)

- Interfaces, migrations, or operational risks:

  - Existing live capability names stay unchanged; the migration is in routing enforcement and authoring guidance, not in official OpenSpec locations.
