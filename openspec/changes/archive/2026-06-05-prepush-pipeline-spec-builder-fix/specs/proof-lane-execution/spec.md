## ADDED Requirements

### Requirement: Pipeline Spec Builder Registry Remains Importable

Pipeline spec proof policy MUST point at canonical importable builder callables.

#### Scenario: registered pipeline spec builders resolve to canonical callables

- GIVEN `.config/tooling/repo/pipeline_specs.toml` lists a pipeline spec builder
- WHEN the pipeline spec policy tests import the configured module and callable
- THEN each configured callable MUST exist and be callable
- AND stale callable names MUST be fixed in the registry instead of restored through alias wrappers
