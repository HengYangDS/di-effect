# Proposal: optional-pydantic-compat-alias-removal

## Summary

Remove the retired optional Pydantic `compat` import alias from active tests and extend
residue-boundary so that alias shape cannot return.

## Problem

The optional Pydantic focused tests still imported
`di_effect_core.optional.frameworks.pydantic` as `compat`. The helpers are canonical active
callables, so the alias only preserved historical compatibility framing in an active test surface.

## Scope

- Replace the optional Pydantic module alias import with direct canonical helper imports.
- Update focused optional Pydantic tests to call those helpers directly.
- Extend residue-boundary coverage for the retired optional Pydantic compat import alias.
- Update proof-baseline authority for the new residue marker.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=optional-pydantic-compat-import-alias-residue; reuse=extend;
  change=active residue-boundary rejects the retired optional Pydantic compat import alias.

## Non-Goals

- Changing optional Pydantic runtime behavior.
- Renaming the canonical optional Pydantic helper module.
- Rewriting archived historical records.
