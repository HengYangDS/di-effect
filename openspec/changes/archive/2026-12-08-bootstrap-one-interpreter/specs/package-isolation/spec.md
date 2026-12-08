## MODIFIED Requirements

### Requirement: Packages Declare The Supported Python Range

Every package MUST declare the Python range `>=3.14,<3.15`, and the repository's declared
environment setup and its test suite MUST run on Python 3.14. Shared runtime helpers MUST live in
the package that owns them; no package MUST depend on, or import from, a removed forwarding package
or compatibility namespace.

#### Scenario: package metadata states the range

- GIVEN the metadata of any package of this repository
- WHEN its required Python range is read
- THEN the range MUST be `>=3.14,<3.15`

#### Scenario: the declared environment setup completes on the supported interpreter

- GIVEN a checkout of the repository with its pinned tools installed
- WHEN the repository's declared environment setup runs
- THEN it MUST complete and create the environment on the declared Python 3.14 interpreter

#### Scenario: each supported version is exercised

- GIVEN the test suite is run for the supported Python versions
- WHEN an interpreter for 3.14 is missing
- THEN the run MUST fail for that version and MUST NOT report it as passed or skipped

#### Scenario: canonical packages own migrated runtime helpers

- GIVEN a runtime helper that once lived in a forwarding package
- WHEN package imports and package metadata are inspected
- THEN callers MUST import the helper from its owning package
- AND no package MUST depend on a removed forwarding package
