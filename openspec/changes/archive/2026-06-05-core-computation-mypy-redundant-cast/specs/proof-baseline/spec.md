# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Core Computation Dependency Validation Stays Mypy-Clean

Core computation dependency-validation helpers MUST preserve mypy-clean type narrowing under the
active proof lane without adding redundant casts after a value is already narrowed.

#### Scenario: primitive dependency warning uses the narrowed target type directly

- GIVEN `Computation.validate_dependencies` has narrowed an injected dependency target before
  checking primitive dependency types
- WHEN `di-effect repo check quality mypy` evaluates the core computation module
- THEN the primitive-type warning branch MUST use the narrowed target type directly
- AND the proof MUST NOT require a redundant cast to access the target type name or warning payload
