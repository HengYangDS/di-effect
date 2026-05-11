# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Python AST Proof Lanes Reuse One Governed Collector Runtime Kernel

Python proof lanes that scan governed repository roots MUST be able to derive allowlist filtering,
parsed-module visitor dispatch, and reusable boundary-parse orchestration from one shared runtime
helper while preserving their existing rule predicates and diagnostics.

#### Scenario: mapping-helper proof checks reuse one shared collector runtime

- GIVEN `check_mapping_helper_usage.py` needs to scan governed Python roots, skip allowlisted paths,
  and run one AST collector per parsed module
- WHEN it evaluates those orchestration mechanics
- THEN it MAY reuse one shared Python AST collector runtime helper for that work
- AND the checker MUST preserve the same proof entrypoint, issue wording, and collector order as
  before the extraction

#### Scenario: boundary-parse collector reuse preserves taint and root semantics

- GIVEN one proof rule needs to flag parser calls whose first argument flows from a governed text
  boundary
- WHEN it reuses the shared boundary-parse collector runtime
- THEN assignment-taint propagation and call matching MUST remain equivalent to the pre-extraction
  behavior
- AND governed root scanning MUST still support allowlist filtering and extensionless githook Python
  entrypoints where configured
