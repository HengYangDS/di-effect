# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: optional pydantic lock family is policy-owned

- GIVEN `.config/tooling/repo/optional_dependencies.toml` declares Pydantic as an optional Pydantic
  2 runtime-present validation surface
- WHEN `di-effect repo check config ci-runtime-policy` evaluates optional dependency posture
- THEN the base optional Pydantic lock MUST pin Pydantic at or above the policy-declared base floor
- AND every optional Pydantic profile lock that pins Pydantic MUST stay in the Pydantic runtime
  family
- AND retired `optional-pydantic-versioned` or `optional-pydantic-versioned` requirement and lock
  artifacts MUST be rejected before merge

#### Scenario: optional pydantic profile floor exceptions are bounded

- GIVEN an optional Pydantic profile lock pins Pydantic below the base optional Pydantic floor
- WHEN `di-effect repo check config ci-runtime-policy` evaluates optional dependency posture
- THEN the lower pin MUST match a policy-declared `profile_floor_exception`
- AND that exception MUST identify the optional profile group, the upstream dependency imposing the
  lower cap, the accepted version prefix, a rationale, and an expiry condition
- AND a declared exception without a matching lock file MUST be reported before merge
