## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: optional pydantic runtime family uses current naming

- GIVEN `.config/tooling/repo/optional_dependencies.toml` declares the active optional Pydantic
  surface
- WHEN `di-effect repo check config ci-runtime-policy` evaluates optional dependency posture
- THEN the policy MUST use `pydantic` as the active runtime family name
- AND it MUST NOT use `versioned-pydantic`, `versioned-pydantic`, or a Pydantic optional-family
  split identity family name as current policy identity
- AND the checker MUST continue to enforce the policy-declared Pydantic base floor and
  `model_validate` validator requirement
- AND retired `optional-pydantic-versioned` and `optional-pydantic-versioned` generated artifacts
  MUST remain rejected
