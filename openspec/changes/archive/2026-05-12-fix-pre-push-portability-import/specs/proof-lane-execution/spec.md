# Delta for Proof Lane Execution

---

## ADDED Requirements

### Requirement: Pre-Push Portability Imports Block Branch Publication

Protected branch publication proof lanes MUST run portability import checks before remote ref
mutation and MUST leave the remote unchanged when a changed file violates the repository
compatibility import boundary.

#### Scenario: portability import check fails before remote mutation

- GIVEN a local branch publication targets `dev` or `master`
- AND a changed file imports a backported typing surface from `typing` instead of
  `typing_extensions`
- WHEN the full pre-push policy lane runs
- THEN the push MUST fail before updating the remote ref
- AND the failure output MUST identify the file and disallowed import

#### Scenario: portability import check passes after remediation

- GIVEN a prior branch publication was blocked by a portability import violation
- AND the changed file uses the repository-approved compatibility import
- WHEN the full pre-push policy lane runs again
- THEN the portability import check MUST pass
