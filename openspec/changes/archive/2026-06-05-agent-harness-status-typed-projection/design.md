# Design: agent-harness-status-typed-projection

---

## Boundary

Residue status rows are dynamic report projections. The helper returns a mutable `dict[str, object]`
because optional fields are added only when source rows contain values. The local variable should
carry that public return type so type checkers do not narrow it to the initial literal value union.

## Rejected Alternatives

- Casting the return value at the end would hide the mismatch at the projection boundary.
- Rebuilding separate dictionaries for each optional field combination would add noise without
  changing the report contract.
