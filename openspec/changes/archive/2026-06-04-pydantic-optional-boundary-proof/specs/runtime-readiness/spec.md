# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: optional pydantic profile floor exceptions are active and bounded

- GIVEN `.config/tooling/repo/optional_dependencies.toml` declares a
  `pydantic.lock_policy.profile_floor_exception`
- WHEN `di-effect repo check config ci-runtime-policy` evaluates optional dependency posture
- THEN the exception MUST identify an optional Pydantic profile lock group
- AND the matching profile lock MUST pin Pydantic below the base optional Pydantic floor with the
  declared accepted version prefix
- AND the matching profile lock MUST lock the upstream dependency named by the exception
- AND an exception whose matching profile lock pins Pydantic at or above the base floor MUST be
  reported as stale before merge
