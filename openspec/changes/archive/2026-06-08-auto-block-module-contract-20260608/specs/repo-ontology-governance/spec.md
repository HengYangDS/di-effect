## ADDED Requirements

### Requirement: Workflow Execution Helpers Stay Scope-Classified

Workflow execution helper modules consumed by docs automation MUST be classified under a typed
module dependency scope.

#### Scenario: docs automation consumes examples projection helper through declared scope

- GIVEN docs auto-block rendering imports `di_effect_tooling.workflow.execution.example_docs`
- WHEN strict publication proof evaluates same-assembly module imports
- THEN `workflow/execution/example_docs.py` MUST be owned by
  `mod:di-effect-tooling.workflow.execution`
- AND docs automation MUST rely on the existing docs-to-workflow execution dependency edge instead
  of adding duplicate projection ownership
