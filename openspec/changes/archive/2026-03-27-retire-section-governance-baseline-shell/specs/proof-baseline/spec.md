# Delta for Proof Baseline

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Empty Tracked Baselines Retire Instead Of Persisting As Shell Files

The repository MUST retire tracked proof baseline artifacts and baseline-only governance surfaces
once the tracked baseline payload reaches zero live entries.

#### Scenario: tracked section-governance trend baseline reaches zero regressions

- GIVEN the tracked section-governance trend baseline summary contains zero violating files and
  zero violations
- WHEN proof-baseline and governance-reporting surfaces are refreshed
- THEN the tracked `resources/locks/section-governance.baseline.json` file MUST be removed
- AND default policy/reporting flows MUST stop passing that baseline path just to preserve a zero
  shell
- AND explicit custom baseline paths MUST remain supported for manual regression comparison
