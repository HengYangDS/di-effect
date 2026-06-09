## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor parser or annotation compatibility paths in active policy helpers.

#### Scenario: Python AST helpers use active parser node shapes

- GIVEN active Python policy helpers inspect AST literals, docstrings, or subscript slices
- WHEN the repository runtime floor is Python 3.12
- THEN those helpers MUST use `ast.Constant` and direct `ast.Subscript.slice` semantics
- AND they MUST NOT retain active `Str`, `NameConstant`, `Num`, `Bytes`, or `Index` compatibility
  branches
- AND focused tests MUST assert the active Python 3.12 parser shape instead of fabricated legacy AST
  nodes
