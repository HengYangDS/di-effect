# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Python AST Proof Lanes Reuse One Bound Alias-Family Kernel

Python proof lanes that repeat the same import-alias family mechanics MUST be able to bind
projected-module and imported-symbol alias families from one shared AST resolution kernel while
preserving their existing diagnostics and local policy ownership.

#### Scenario: mapping-helper proof checks reuse bound alias-family resolvers

- GIVEN `check_mapping_helper_usage.py` needs multiple JSON, TOML, text IO, loader, and hook alias
  families over the same shared AST resolution primitives
- WHEN it binds those repeated families from the shared resolution kernel
- THEN it MAY reuse one bound alias-family helper for that work
- AND the checker MUST preserve the same issue wording, collector order, and rule-local policy
  tables as before the extraction

#### Scenario: bound alias-map resolvers keep caller-controlled symbol selection

- GIVEN one proof rule needs to bind a stable import source module but still vary the allowed symbol
  set at the call site
- WHEN it uses the shared bound alias-map resolver
- THEN the source module binding MUST remain fixed by the shared helper
- AND allowed symbol selection MUST remain local to the caller rather than being hard-coded in the
  kernel
