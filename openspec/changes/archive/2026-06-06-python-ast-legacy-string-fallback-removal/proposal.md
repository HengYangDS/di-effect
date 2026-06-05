# Proposal: python-ast-legacy-string-fallback-removal

## Summary

Remove a retired Python AST string-node fallback from package import discovery and extend
residue-boundary so old AST literal compatibility branches cannot return to active source.

## Problem

The active runtime floor is Python 3.12, and proof-baseline already requires AST helpers to use
current parser node shapes. Package import discovery still read `node.s` after checking
`node.value`, preserving an old string-node compatibility branch in active policy code.

That fallback kept pre-current AST residue in a helper that only needs Python 3.12 `ast.Constant`
semantics.

## Scope

- Remove the old `node.s` fallback from package import discovery.
- Add focused test coverage that asserts the helper uses `ast.Constant` and does not read `node.s`.
- Extend residue-boundary to reject old AST literal fallback markers in active source.
- Update proof-baseline coverage for the removed AST fallback marker family.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=python-ast-literal-fallback-residue; reuse=extend; change=active
  residue-boundary rejects retired Python AST literal fallback markers.

## Non-Goals

- Changing package import-contract semantics.
- Adding compatibility with older Python parser output.
- Removing historical archive records.
