## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Hosted command-plane import readiness catches docstring-parser conflicts early

- GIVEN the hosted Python portability lane installs both Cyclopts and pydoclint dependencies
- AND those dependencies may resolve different distributions that share the `docstring_parser`
  import package
- WHEN runtime readiness or focused command-plane tests evaluate the command help surface
- THEN the repo-owned pydoclint compatibility boundary MUST make pydoclint imports succeed with the
  official `docstring-parser` package installed
- AND the proof MUST cover the root command help path that loads command-plane registry entries
- AND the failure MUST be reproducible by a focused test before the broad hosted portability sweep
  is treated as the first detection point
