# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default. CI runtime
policy checks that compose the Python portability authority MUST keep a strict-audit-clean typed
boundary for the authority fields they consume.

#### Scenario: CI runtime policy consumes the authority through a typed boundary

- GIVEN the CI runtime policy checker composes the Python portability authority
- WHEN it validates package Python policy, hosted CI, and local emulator surfaces
- THEN the authority payload consumed by helper functions MUST be typed by the fields required for
  validation
- AND the checker MUST NOT use a broad `Any` parameter or strict-audit suppression to consume the
  authority object
