## ADDED Requirements

### Requirement: The proof runs the DuckLake acceptance

The full proof MUST run the repository's DuckLake acceptance, the two-process write conflict
included, against a catalog and a data directory the check creates itself, and MUST fail when that
acceptance fails.

#### Scenario: the proof runs the acceptance against a catalog it creates

- GIVEN a DuckLake acceptance that runs only when a catalog and a data directory are named
- WHEN the full proof runs
- THEN it creates both, names them to the acceptance, and reports the gate's outcome from the
  acceptance's exit code

#### Scenario: a broken write-conflict obligation fails the proof

- GIVEN a DuckLake write path that no longer refuses a conflicting concurrent update
- WHEN the full proof runs
- THEN the acceptance fails and the proof MUST NOT report itself as proven
