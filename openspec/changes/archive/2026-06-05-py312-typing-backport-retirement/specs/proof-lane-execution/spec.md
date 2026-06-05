## MODIFIED Requirements

### Requirement: Pre-Push Portability Imports Block Branch Publication

Local branch-publication proof lanes MUST block remote mutation before publication when changed
Python files reintroduce portability imports that conflict with the active Python runtime floor.

#### Scenario: portability import check fails before remote mutation

- GIVEN a local branch publication targets `dev` or `master`
- AND a changed file imports a typing surface from `typing_extensions` that is available from Python
  3.12 stdlib `typing`
- WHEN the full pre-push policy lane runs
- THEN the push MUST fail before updating the remote ref
- AND the failure output MUST identify the file and disallowed import
