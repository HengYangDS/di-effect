# Delta for agent-surface-contracts

______________________________________________________________________

## ADDED Requirements

### Requirement: Propose Workflow Frontloads Subject And Reuse Decisions

Tracked shared propose workflow guidance MUST frontload stable `subject=` and explicit `reuse=`
decisions before proposal or delta-spec drafting begins.

#### Scenario: shared propose skill prompts routing preflight first

- GIVEN a maintainer or agent uses the tracked shared propose skill
- WHEN it prepares a new or existing change for drafting
- THEN it MUST resolve the stable `subject=` for each intended capability bullet first
- AND it MUST choose the explicit `reuse=` decision before drafting proposal or spec artifacts

#### Scenario: propose preflight stays anchored on official OpenSpec semantics

- GIVEN the repository publishes repo-local OpenSpec workflow guidance
- WHEN that guidance references propose behavior
- THEN it MUST keep official OpenSpec CLI status and instruction surfaces as execution authority
- AND it MUST NOT introduce a second proposal lifecycle outside the official CLI
