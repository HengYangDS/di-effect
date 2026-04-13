# Delta for Proof Baseline

______________________________________________________________________

## ADDED Requirements

### Requirement: Empty Tracked Baselines Retire Instead Of Persisting As Shell Files

The repository MUST retire tracked proof baseline artifacts and baseline-only governance surfaces
once the tracked baseline payload reaches zero live entries.

#### Scenario: tracked ty baseline reaches zero diagnostics

- GIVEN the tracked `ty` baseline contains zero diagnostics
- WHEN repository proof-baseline inputs are refreshed
- THEN the tracked baseline file and its baseline-only governance/reporting surfaces MUST be
  removed
- AND `ty` execution without a tracked baseline MUST treat all current diagnostics as live debt

#### Scenario: tracked vale baseline reaches zero alerts

- GIVEN the tracked `vale` baseline contains zero alerts
- WHEN the tracked proof-baseline artifacts are refreshed
- THEN the tracked baseline file MUST be removed
- AND Vale execution without a tracked baseline MUST compare against an empty baseline set

#### Scenario: tracked pydoclint baseline reaches zero findings

- GIVEN the repository no longer uses a tracked `pydoclint` baseline to suppress live findings
- WHEN proof-baseline docs and policy allowlists are refreshed
- THEN empty tracked pydoclint baseline artifacts MUST be removed
- AND the official runbook surface MUST stop advertising refresh flows for that retired baseline
