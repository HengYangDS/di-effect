## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor syntax exclusions.

#### Scenario: root bootstrap surfaces use the same Python-native syntax gate

- GIVEN the repository runtime floor is Python 3.12
- AND a governed root-level Python bootstrap surface such as pytest configuration, interpreter
  startup code, or repo path bootstrap code is loaded by local or push policy
- WHEN the default or strict Ruff lint lane evaluates that surface
- THEN it MUST apply the same Python 3.12-native typing modernization requirements as package, hook,
  test, and tool modules
