# Delta for Proof Baseline

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Empty Tracked Baselines Retire Instead Of Persisting As Shell Files

The repository MUST retire tracked proof baseline artifacts and baseline-only governance surfaces
once the tracked baseline payload reaches zero live entries.

#### Scenario: tracked doc-format baseline reaches zero issues

- GIVEN the repository no longer carries a tracked `doc_format` baseline file for known formatting
  debt
- WHEN proof-baseline policy surfaces are refreshed
- THEN the default `doc_format` policy MUST stop advertising a baseline path just to preserve a
  zero shell
- AND doc-format checks without an explicit baseline path MUST treat the baseline set as empty
- AND explicit custom baseline paths MUST remain supported and MUST fail fast when the path is
  missing
