## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: profile-repair maintenance command updates help projection lock

- GIVEN a newly registered OpenSpec profile-repair maintenance command exists on the command plane
- WHEN protected branch publication evaluates CLI help-contract parity
- THEN `resources/locks/cli-help-contract.lock.json` MUST include that command's public help
  projection
- AND the lock MUST be refreshed through `di-effect repo check cli help-contract --write`
