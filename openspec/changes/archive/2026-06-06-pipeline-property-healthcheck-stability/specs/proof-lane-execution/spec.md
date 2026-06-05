# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Changed-Test Property Generators Stay Healthcheck-Stable

Property tests that can run under governance-critical changed-test publication lanes MUST avoid
avoidable slow-generation health-check failures when an equivalent bounded strategy can produce the
same semantic cases directly.

#### Scenario: pipeline cycle property uses direct unique step-name generation

- GIVEN the changed-test lane includes pipeline property tests
- WHEN Hypothesis generates step names for cycle-validation properties
- THEN the generator MUST produce unique step names from a bounded size without filtering arbitrary
  text values
- AND the property MUST continue proving that strict pipeline validation reports cycles

#### Scenario: pipeline unknown-edge property uses direct unique step-name generation

- GIVEN the changed-test lane includes pipeline property tests
- WHEN Hypothesis generates step names for unknown-edge validation properties
- THEN the generator MUST produce unique step names from a bounded size without filtering arbitrary
  text values
- AND the property MUST continue proving that strict pipeline validation reports unknown edge
  references
