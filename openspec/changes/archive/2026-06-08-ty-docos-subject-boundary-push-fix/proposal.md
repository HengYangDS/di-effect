# Proposal: Ty DocOS Subject Boundary Push Fix

## Why

The maintainer push full policy gate reached `ty` after the dependency/tooling upgrade stack and
reported DocOS subject-closure diagnostics in:

- `di_effect_tooling.docs.artifacts.fact_ledger`
- `di_effect_tooling.docs.artifacts.manifest`
- `di_effect_tooling.mcp.servers.ssot_subjects`

The affected code crosses generated JSON/TOML payload boundaries. Runtime checks already validate
shape, but `ty` needs explicit typed narrowing before `.get(...)` access or assignment to concrete
mapping variables.

## What Changes

- Cast validated manifest rows to typed mappings before consuming them.
- Avoid assigning optional discovered manifest entries into a non-optional local variable.
- Cast loaded subject-closure payloads after success checks before projecting MCP responses.
- Preserve existing generated payloads and MCP tool behavior.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=docos-subject-typed-boundaries; reuse=extend; change=DocOS
  subject-closure proof helpers must narrow generated payload mappings before typed proof gates
  consume them; facet:surface=mcp; facet:lifecycle=validation; facet:authority=repo-local

## Non-Goals

- No change to generated DocOS artifact schemas.
- No change to MCP subject tool response fields.
- No broad refactor of manifest or fact-ledger generation.

## Impact

- The full policy `ty` gate can validate the DocOS subject-closure surfaces introduced by the
  current dev closeout stack.
