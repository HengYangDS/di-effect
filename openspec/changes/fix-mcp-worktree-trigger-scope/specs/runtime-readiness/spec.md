## ADDED Requirements

### Requirement: Host Env Requirements Installs Filter Inapplicable Marker Rows

Repo-owned pip requirement installation MUST evaluate requirement markers for the active interpreter
before invoking pip so universal lockfiles do not emit warnings for packages that are not applicable
on the current platform.

#### Scenario: platform-specific lock row does not reach pip on another platform

- GIVEN a universal lockfile contains a requirement with a marker that does not match the active
  interpreter
- WHEN the repo-owned requirements installer invokes pip for that lockfile
- THEN it MUST omit that requirement from the temporary pip input
- AND pip MUST NOT emit a marker-mismatch warning for that omitted requirement

#### Scenario: matching and unmarked requirements still install

- GIVEN a universal lockfile contains unmarked requirements and marker-matching requirements
- WHEN the repo-owned requirements installer invokes pip for that lockfile
- THEN those applicable requirements MUST remain in the pip input
- AND the tracked lockfile MUST remain unchanged
