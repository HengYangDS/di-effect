## MODIFIED Requirements

### Requirement: Hosted CI Bootstrap Uses Explicit Repository Wrapper And Python Contracts

Hosted CI and local CI emulation MUST resolve the repository `di-effect` wrapper and Python runtime
through explicit repository-owned contracts before running policy, pre-commit, test, or secret
scanning gates.

#### Scenario: optional pydantic smoke retries isolated pip installs

- GIVEN a hosted CI optional pydantic smoke job installs an optional lockfile into its isolated venv
- WHEN a pip install command fails because a package download is interrupted
- THEN the smoke script MUST retry the same pip install command within a bounded attempt budget
- AND the retry MUST apply before `pip check` and the optional pydantic focused tests run
- AND the script MUST preserve the isolated venv and lockfile authority
