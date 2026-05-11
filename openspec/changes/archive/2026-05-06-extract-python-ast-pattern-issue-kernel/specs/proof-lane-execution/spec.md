# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Python AST Proof Lanes Reuse One Ordered Issue-Pattern Kernel

Python proof lanes that flag repeated AST usage shapes MUST be able to derive ordered import,
attribute-call, and single-hop private-wrapper issue matching from one shared pattern helper while
preserving their existing diagnostics and rule sequence.

#### Scenario: mapping-helper generic-helper checks reuse one ordered pattern helper

- GIVEN `check_mapping_helper_usage.py` needs to flag import-from symbols, module-backed helper
  calls, and single-hop private-wrapper forwards inside one proof lane
- WHEN it evaluates those repeated AST pattern mechanics
- THEN it MAY reuse one shared Python AST pattern helper for that work
- AND the checker MUST preserve the same issue wording and declared rule order as before the
  extraction

#### Scenario: declared pattern order remains authoritative

- GIVEN one proof lane declares multiple AST issue rules over the same parsed module
- WHEN the shared pattern helper evaluates those rules
- THEN collected issues MUST be emitted in declared rule order
- AND matching nodes within one rule MUST continue to preserve the helper's existing traversal order
