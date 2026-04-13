# Proposal: Retire proof hygiene residue

## Why

Full proof lanes still carry recurring hygiene residue that does not represent runtime regressions but
still blocks clean verification:

- archived OpenSpec Markdown still contains UTF-8 BOM drift that `fix-byte-order-marker` removes on
  every full CI run; and
- policy-governed MCP helper modules and local lint tests retain docstring or lint drift that keeps
  `pydoclint` and `ruff` red.

As long as those residues remain tracked, full proof runs mutate the workspace and hide the real
failing baseline behind repeated autofixes.

______________________________________________________________________

## What Changes

- Normalize archived OpenSpec Markdown to canonical UTF-8 without BOM so proof lanes stop creating
  repeated archive drift.
- Align targeted MCP helper docstrings and local lint fixtures with the current `proof-baseline`
  lint contract.
- Keep the cleanup non-semantic: no runtime behavior or public API changes.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: primary invariant=baseline proof lanes stay clean, repeatable, and fail only on live contract drift; change=retire recurring archive-encoding residue and helper-docstring lint drift from tracked proof surfaces before a full proof run is considered stable; facet:lifecycle=validation; facet:surface=cli,docs; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- [openspec/changes/archive/\*\*](..)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/catalog.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/catalog.py)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/spec.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/spec.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/env.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/env.py)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py)
- [tests/unit/di_effect_tooling/test_mcp_cli.py](../../../../tests/unit/di_effect_tooling/test_mcp_cli.py)
- [openspec/specs/proof-baseline/spec.md](../../../specs/proof-baseline/spec.md)
