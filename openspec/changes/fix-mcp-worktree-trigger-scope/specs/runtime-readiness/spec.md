## ADDED Requirements

### Requirement: Host Env Requirements Installs Filter Inapplicable Marker Rows

Repo-owned pip requirement installation and root launcher host-env repair MUST evaluate requirement
markers for the active interpreter before invoking pip so universal lockfiles do not emit warnings
for packages that are not applicable on the current platform.

#### Scenario: platform-specific lock row does not reach pip on another platform

- GIVEN a universal lockfile contains a requirement with a marker that does not match the active
  interpreter
- WHEN the repo-owned requirements installer invokes pip for that lockfile
- THEN it MUST omit that requirement from the temporary pip input
- AND pip MUST NOT emit a marker-mismatch warning for that omitted requirement

#### Scenario: root launcher repairs a non-import-ready host env

- GIVEN the canonical host env is present but the command plane is not import-ready
- AND the universal lockfile contains a requirement with a marker that does not match the active
  interpreter
- WHEN the root `di-effect` launcher invokes pip to repair the host env
- THEN the launcher MUST pass pip a temporary marker-filtered requirements file
- AND pip MUST NOT receive the inapplicable lock row

#### Scenario: matching and unmarked requirements still install

- GIVEN a universal lockfile contains unmarked requirements and marker-matching requirements
- WHEN the repo-owned requirements installer invokes pip for that lockfile
- THEN those applicable requirements MUST remain in the pip input
- AND the tracked lockfile MUST remain unchanged
