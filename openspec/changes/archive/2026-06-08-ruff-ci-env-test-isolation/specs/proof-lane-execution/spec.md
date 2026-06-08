# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: CLI Proof Tests Isolate Ambient Hosted CI Output Defaults

CLI proof-lane tests that assert non-CI command shapes MUST isolate ambient hosted CI variables when
the command implementation also supports CI-specific default output behavior.

#### Scenario: Ruff non-CI command-shape tests ignore ambient GitLab CI

- GIVEN Ruff command generation defaults to GitLab output when `GITLAB_CI` is enabled
- AND a unit test asserts the non-CI `ruff check` command shape
- WHEN the test runs inside hosted GitLab CI
- THEN the test MUST clear the ambient CI output-format environment before invoking the command
- AND a separate focused test MUST cover the explicit GitLab default-output behavior
