## MODIFIED Requirements

### Requirement: Pipeline Spec Builder Registry Remains Importable

Pipeline spec proof policy MUST point at canonical importable builder callables.

#### Scenario: feature-store pipeline spec registry follows the private support module

- GIVEN `.config/tooling/repo/pipeline_specs.toml` declares `stage5_feature_store_spec`
- WHEN pipeline spec policy imports the configured builder
- THEN the module MUST resolve to `examples.data_platform.feature_store._workflow.pipeline`
- AND the callable MUST remain `build_feature_store_spec`
- AND maintainers MUST update the registry when support package paths become private instead of
  preserving retired public-looking package aliases
