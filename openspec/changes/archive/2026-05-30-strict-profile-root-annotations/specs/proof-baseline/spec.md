## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor syntax exclusions.

#### Scenario: root bootstrap strict profiles require annotation completeness

- GIVEN the repository runtime floor is Python 3.12
- AND root pytest configuration or repo path bootstrap code participates in local or protected
  branch publication proof
- WHEN the strict Ruff audit evaluates those surfaces
- THEN it MUST report missing public or private function annotations before remote publication
- AND the repair MUST add precise annotations or explicit dynamic boundaries rather than exception
  budgets or skipped strict-audit lanes
