# Delta for pipeline-ir

---

## ADDED Requirements

### Requirement: Capability Rail Uses Compiler-Led IR And Evidence As The Reference Path

Capability implementations MUST use compiler-led IR, stable artifacts, and evidence envelopes as the
reference path when moving from authored capability specs to adapter or worker execution.

#### Scenario: capability execution has an inspectable lowering path

- GIVEN a capability author declares a pipeline or future capability spec
- WHEN the capability is compiled for local execution, external projection, or proof
- THEN the compiled output MUST expose a stable intermediate artifact or compiled source
- AND the execution/projection path MUST preserve enough evidence to prove what was run or emitted
- AND vendor-specific output MUST remain downstream from the compiled artifact

#### Scenario: data pipeline IR remains the current proof point

- GIVEN maintainers need to demonstrate the capability rail in the current current runtime line
  epoch
- WHEN they select a proof path
- THEN the existing pipeline spec to IR/CAS/envelope to compiled orchestration source path MUST be
  treated as the current reference implementation
- AND future IR families MAY be planned only when their current-vs-target gap and proof obligations
  are explicitly recorded
