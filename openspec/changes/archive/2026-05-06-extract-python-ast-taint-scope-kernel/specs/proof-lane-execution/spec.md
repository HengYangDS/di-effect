# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Python AST Proof Visitors Reuse One Taint-Scope Runtime Kernel

Python proof lanes that track inherited name taint across `ast` visitors MUST be able to derive
scope inheritance, assignment-target discovery, and normalized issue collection from one shared
runtime helper while preserving their existing rule predicates and diagnostics.

#### Scenario: mapping-helper proof visitors reuse one shared visitor mechanics layer

- GIVEN `check_mapping_helper_usage.py` needs inherited scopes for line-read, JSON-write,
  TOML-write, direct-text, or boundary-parse checks
- WHEN it instantiates its rule-specific visitors
- THEN those visitors MAY reuse one shared Python AST taint-scope runtime helper for nested scope
  push/pop, assignment-target propagation, and issue collection
- AND the checker MUST preserve the same proof entrypoint and issue wording as before the extraction

#### Scenario: shared target-name iteration stays stable across AST helpers

- GIVEN repository AST helpers need local assignment-target names from `ast.Assign` or
  `ast.AnnAssign` targets
- WHEN they walk simple names, tuples, or lists
- THEN they MUST derive those target names through one shared helper
- AND target discovery behavior MUST remain semantically equivalent to the pre-extraction logic
