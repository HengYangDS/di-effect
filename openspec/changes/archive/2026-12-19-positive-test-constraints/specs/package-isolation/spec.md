## MODIFIED Requirements

### Requirement: Packages Declare The Supported Python Range

Every package MUST declare the Python range `>=3.14,<3.15`, and the repository's declared
environment setup and its test suite MUST run on Python 3.14. Shared runtime helpers MUST live in
the package that owns them; every internal `di_effect_*` import and every internal distribution
dependency MUST name a workspace package under `packages/`.

#### Scenario: package metadata states the range

- GIVEN the metadata of any package of this repository
- WHEN its required Python range is read
- THEN the range MUST be `>=3.14,<3.15`
- Acceptance:
  tests/unit/repository/test_package_isolation.py::test_every_manifest_declares_the_supported_range

#### Scenario: the declared environment setup completes on the supported interpreter

- GIVEN a checkout of the repository with its pinned tools installed
- WHEN the repository's declared environment setup runs
- THEN it MUST complete and create the environment on the declared Python 3.14 interpreter
- Acceptance:
  tests/unit/repository/test_interpreter_matrix.py::test_the_declared_setup_creates_the_environment_on_the_declared_interpreter,
  tests/unit/repository/test_repository_checks.py::test_the_declared_setup_is_the_task_the_pipelines_run

#### Scenario: each supported version is exercised

- GIVEN the test suite is run for the supported Python versions
- WHEN an interpreter for 3.14 is missing
- THEN the run MUST fail for that version and MUST NOT report it as passed or skipped
- Acceptance:
  tests/unit/repository/test_interpreter_matrix.py::test_a_missing_interpreter_fails_the_run

#### Scenario: canonical packages own migrated runtime helpers

- GIVEN a runtime helper lives in a workspace package
- WHEN package imports and package metadata are inspected
- THEN callers MUST import the helper from its owning workspace package
- AND every internal distribution a manifest declares MUST be one of the workspace packages
- Acceptance:
  tests/unit/repository/test_layer_direction.py::test_every_internal_import_root_is_a_workspace_package,
  tests/unit/repository/test_layer_direction.py::test_an_import_root_outside_the_workspace_packages_fails,
  tests/unit/repository/test_package_isolation.py::test_internal_distributions_are_workspace_packages
