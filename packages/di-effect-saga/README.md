# di-effect-saga

Saga orchestration helpers for di-effect.

Focus:
- Step definitions with compensation
- Saga execution with rollback support

Public API notes:
- `di_effect_saga.saga.SagaStep` defines a saga step.
- `di_effect_saga.saga.run_saga` executes steps with compensation on failure.
