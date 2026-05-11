# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Python AST Proof Lanes Reuse One Name-Resolution Runtime Kernel

Python proof lanes that inspect import aliases or direct module-backed calls MUST be able to derive
import alias discovery, dotted attribute resolution, direct call matching, and positional-or-keyword
argument lookup from one shared runtime helper while preserving their existing rule predicates and
diagnostics.

#### Scenario: mapping-helper proof checks reuse one shared resolution layer

- GIVEN `check_mapping_helper_usage.py` needs to resolve direct imports, `from ... import ...`
  aliases, dotted module attributes, or direct `module.function(...)` calls
- WHEN it evaluates those low-level AST resolution mechanics
- THEN it MAY reuse one shared Python AST resolution helper for that work
- AND the checker MUST preserve the same proof entrypoint and issue wording as before the extraction

#### Scenario: positional and keyword argument lookup remain equivalent

- GIVEN one proof rule needs an argument that may be passed by position or keyword
- WHEN it reads that argument through the shared AST resolution helper
- THEN the helper MUST return the same effective argument node as the pre-extraction logic
- AND keyword lookup MUST remain available when the positional slot is absent
