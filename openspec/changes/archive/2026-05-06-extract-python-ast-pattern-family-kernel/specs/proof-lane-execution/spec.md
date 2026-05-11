# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Python AST Proof Lanes Reuse One Pattern-Family Kernel

Python proof lanes that repeat generic pattern families MUST be able to derive import-plus-
attribute issue families and canonical helper-name resolution over direct and module-backed calls
from one shared pattern helper while preserving local policy rows, diagnostics, and rule ordering.

#### Scenario: mapping-helper generic rows expand through one shared pattern-family helper

- GIVEN `check_mapping_helper_usage.py` declares local generic-helper policy rows with issue text
  and path allowlists
- WHEN it expands those rows into ordered import and attribute-call issue rules
- THEN it MAY reuse one shared pattern-family helper for that expansion
- AND the checker MUST preserve the same rule order and issue wording as before the extraction

#### Scenario: single-hop private-wrapper resolution accepts direct and module-backed helpers

- GIVEN one proof rule needs to resolve a canonical helper name from either a direct imported alias
  or a `module_alias.helper(...)` call
- WHEN it uses the shared pattern-family helper-name resolver
- THEN the resolver MUST return the canonical helper name only for allowed helper names
- AND foreign attribute calls or unbound module aliases MUST not resolve successfully
