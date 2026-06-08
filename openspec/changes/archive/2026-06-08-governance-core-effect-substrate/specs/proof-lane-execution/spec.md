## ADDED Requirements

### Requirement: Governance Policy Runtime Uses Core Effect Capabilities

Governance policy runtime surfaces MUST use the core DI-Effect substrate for new policy programs:
core `Effect` for execution, core `PolicyContext` for policy input, injected core `Clock` for time,
injected core `EventBus` for event publication, and injected evidence capability for evidence
publication.

#### Scenario: governance policy program publishes event and evidence through injected capabilities

- GIVEN a governance policy effect program has a `PolicyContext`, policy rules, a core clock, a core
  event bus, and an evidence sink
- WHEN the program runs
- THEN policy rules MUST evaluate through the core policy engine
- AND the event timestamp MUST come from the injected clock
- AND the event MUST publish through the injected event bus
- AND evidence MUST record through the injected evidence sink

#### Scenario: event publication failure stays in core Result

- GIVEN the injected event bus rejects a governance policy event
- WHEN the governance policy effect program runs
- THEN the program MUST return a core `Result.failure`
- AND it MUST NOT record evidence after the event publication failure

#### Scenario: evidence publication failure stays in core Result

- GIVEN policy evaluation and event publication succeed
- AND the injected evidence sink rejects the evidence payload
- WHEN the governance policy effect program runs
- THEN the program MUST return a core `Result.failure`
- AND the failure MUST preserve the evidence sink error

#### Scenario: substrate is additive

- GIVEN existing policy checks still use their current command and rendering paths
- WHEN the governance core-effect substrate is introduced
- THEN existing command semantics MUST remain unchanged
- AND future policy migrations MAY adopt the substrate one check at a time
