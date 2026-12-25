## ADDED Requirements

### Requirement: Dagster Refuses A Step Whose Callable Cannot Take Its Inputs

A Dagster job or definitions build MUST refuse with `ValueError`, naming the step, when a compute
step's callable cannot be called with the step's compiled inputs as positional arguments. A
callable with an extra defaulted parameter, with variable positional arguments, or whose
signature cannot be read MUST be accepted, and source and sink steps MUST NOT be checked.

#### Scenario: a compute step whose callable cannot take its input is refused at build time

- GIVEN a compiled pipeline whose compute step declares an input and whose callable takes no
  positional parameter
- WHEN its Dagster job is built
- THEN the build MUST raise `ValueError` naming the step
- Acceptance:
  tests/unit/di_effect_orchestration/test_dagster_step_parameters.py::test_build_dagster_job_refuses_a_step_whose_callable_cannot_take_its_inputs

#### Scenario: optional and variable parameters are accepted

- GIVEN compute steps whose callables take their input, an extra defaulted parameter, or
  variable positional arguments, and a sink step whose callable takes no parameter
- WHEN their Dagster jobs are built
- THEN the build MUST succeed
- Acceptance:
  tests/unit/di_effect_orchestration/test_dagster_step_parameters.py::test_build_dagster_job_accepts_steps_that_can_take_their_inputs
