## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts governance language help delegation proof uses public help text

- GIVEN a governance language check leaf has been migrated to `kind = "cyclopts_app"`
- WHEN repo command help delegation tests assert the public `--help` output
- THEN the proof token MUST come from the stable Cyclopts public help text
- AND the proof MUST NOT require legacy `RootIssueCheck` title text to appear as the help summary
