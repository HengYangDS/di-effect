# Proposal: py312-ast-static-string-residue

---

## Why

The active Python AST inspection helper still kept an `ast.Str` branch while resolving static string
literals for inline Python command scans. Python 3.12 parses string literals as `ast.Constant`, and
the live proof-baseline contract already requires active AST helpers to avoid legacy literal-node
compatibility branches.

---

## What Changes

In scope:

- Remove the active `ast.Str` fallback from shared Python AST inspection.
- Keep inline Python command scanning on the Python 3.12 `ast.Constant` parser shape.
- Add a focused test that rejects reintroducing the legacy branch in the active helper.

Out of scope:

- Rewriting archived evidence that records older AST behavior.
- Changing inline Python command scan semantics beyond removing the retired node branch.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=python-ast-inspection; reuse=extend; change=active AST inspection uses
  current Python 3.12 literal node shapes for static string resolution

---

## Impact

- Affected code:

  - `di_effect_tooling.repo.python_ast.inspection`

- Validation:

  - focused Python AST inspection tests
  - portability import tests that exercise inline Python command scans
  - proof-baseline/OpenSpec validation
