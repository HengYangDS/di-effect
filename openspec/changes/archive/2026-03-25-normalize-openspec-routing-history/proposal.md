# Proposal: Normalize OpenSpec Routing History

______________________________________________________________________

## Why

The repository now derives OpenSpec routing signals from live boundary docs plus tracked
change metadata, which makes dynamic taxonomy review materially stronger than the previous
manual approach. The remaining weakness is historical interpretation: some archived
changes still use older `via=` labels that no longer match the current live sub-capability
names, and older pre-routing changes have no `via=` at all.

Those records should remain intact as archive evidence. Rewriting archives would conflate
historical truth with current taxonomy. What is needed instead is a live normalization
contract that lets the repository interpret historical route aliases and explicitly label
coverage gaps, so maintainers can reason about dynamic MECE with full context.

______________________________________________________________________

## What Changes

In scope:

- let live capability boundary docs publish optional historical route aliases for canonical
  sub-capabilities without making those aliases valid for new active proposals;
- normalize archived route history in the derived routing-signal generator by resolving
  historical aliases through the live boundary docs;
- make routing-signal output explicitly distinguish normalized historical aliases from
  unresolved aliases and from proposals created before `via=` metadata existed.

Out of scope:

- rewriting archived proposal text to current `via=` labels;
- permitting active proposals to use deprecated alias labels instead of current canonical
  sub-capability names;
- changing the live top-level capability map or promoting new capabilities.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `governance`: primary invariant=dynamic taxonomy review must interpret historical route labels through one live normalization contract instead of archive rewrites or ad hoc judgment; via=taxonomy-governance; change=allow live boundary docs to publish historical route aliases for derived evidence while keeping canonical sub-capability labels authoritative for new work.
- `quality`: primary invariant=routing-signal evidence must explain normalized history and metadata gaps without overstating confidence; via=evidence-thresholds; change=normalize historical alias routes in derived reports and make pre-routing or unresolved coverage gaps explicit.

If one work item spans multiple independent primary invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [openspec/specs/README.md](../../../specs/README.md)
  - supporting capability boundary docs under [openspec/specs/](../../../specs)
  - [OpenSpec governance-oriented spec group](../../../specs/README.md#governance-oriented)
  - [OpenSpec quality-oriented spec group](../../../specs/README.md#quality-oriented)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo)
  - [scripts/maintenance/generate_openspec_routing_signals.py](../../../../scripts/maintenance/generate_openspec_routing_signals.py)
  - [skills/di-effect-openspec-workflow/](../../../../skills/di-effect-openspec-workflow)
  - [tests/unit/di_effect_tooling/](../../../../tests/unit/di_effect_tooling)
  - [tests/unit/scripts/](../../../../tests/unit/scripts)

- Interfaces, migrations, or operational risks:

  - maintainers will use live historical-alias metadata to interpret archived route history
    instead of hand-curated remapping notes;
  - active proposal validation will remain strict on canonical `via=` labels, so alias
    support must be scoped carefully to derived evidence only.
