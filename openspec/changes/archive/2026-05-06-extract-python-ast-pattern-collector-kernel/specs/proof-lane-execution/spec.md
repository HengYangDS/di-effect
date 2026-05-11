# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Python AST Proof Lanes Reuse One Pattern-Collector Runtime Kernel

Python proof lanes that dispatch one ordered pattern-rule family per parsed module MUST be able to
reuse one shared governed pattern-collector runtime while preserving their existing rule builders,
diagnostics, and collector ordering.

#### Scenario: mapping-helper generic-helper collection reuses the shared pattern runtime

- GIVEN `check_mapping_helper_usage.py` builds one ordered generic-helper rule family per parsed
  module
- WHEN it dispatches those rules over governed repository roots
- THEN it MAY reuse one shared pattern-collector runtime for that orchestration
- AND the checker MUST preserve the same issue wording, rule order, and governed root scope as
  before the extraction

#### Scenario: shared pattern runtime preserves governed filtering

- GIVEN one proof lane reuses the shared pattern-collector runtime over governed roots
- WHEN allowlisted paths or extensionless githook entrypoints are present
- THEN allowlisted paths MUST still be skipped
- AND configured extensionless githook Python entrypoints MUST still be scanned
