# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Python AST Proof Lanes Reuse One Visitor-Builder Collector Kernel

Python proof lanes that run one issue-collecting visitor per parsed module MUST be able to reuse one
shared visitor-builder collector runtime while preserving their existing visitor semantics,
diagnostics, and collector ordering.

#### Scenario: mapping-helper proof checks reuse the shared visitor lifecycle runtime

- GIVEN `check_mapping_helper_usage.py` owns multiple visitor-based collectors with different local
  constructor arguments
- WHEN those collectors run one visitor per parsed module
- THEN they MAY reuse one shared visitor-builder collector runtime for that lifecycle
- AND the checker MUST preserve the same issue wording, path policy, and collector ordering as
  before the extraction

#### Scenario: shared visitor-builder runtime preserves governed filtering

- GIVEN one proof collector uses the shared visitor-builder runtime over governed repository roots
- WHEN allowlisted paths or extensionless githook entrypoints are present
- THEN allowlisted paths MUST still be skipped
- AND configured extensionless githook Python entrypoints MUST still be scanned
