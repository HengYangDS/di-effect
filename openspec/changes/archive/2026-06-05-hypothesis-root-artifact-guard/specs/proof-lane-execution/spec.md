## MODIFIED Requirements

### Requirement: Changed-Test Proof Subprocesses Isolate Hook Control Env

Changed-test proof subprocesses MUST isolate hook-control environment from the delegated pytest run
and MUST delegate pytest basetemp selection to the test-runner owner so each proof run uses isolated
runner state.

#### Scenario: public proof launcher routes Hypothesis storage under var

- GIVEN a local proof run starts through the public `./di-effect` launcher
- AND the host environment has no custom `HYPOTHESIS_STORAGE_DIRECTORY`
- WHEN the launched Python process imports Hypothesis helpers that write storage-backed constants
- THEN Hypothesis storage MUST resolve under `var/cache/hypothesis`
- AND the proof run MUST NOT create `.hypothesis` in the repository root
