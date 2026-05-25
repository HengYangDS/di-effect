## ADDED Requirements

### Requirement: Parallel Proof Steps Emit Flushed Labels

Partitioned proof-lane execution MUST emit labels for secondary parallel steps through the same
flushed default output path used by serial steps.

#### Scenario: secondary labels precede subprocess output

- GIVEN a partitioned proof lane runs primary serial steps and secondary parallel steps
- AND the caller does not provide a custom step emitter
- WHEN a secondary step starts
- THEN the secondary step label MUST be written through the shared default step emitter
- AND the label MUST be flushed before the secondary command can stream subprocess output
- AND serial and parallel phases MUST NOT use different default label emitters
