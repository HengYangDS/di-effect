# Delta for control-plane-coordination

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Explicit Task Ref Archive Cleanup Preserves Recovery

The repository MUST provide one explicit local-first task-ref archive cleanup surface that preserves
recoverable history before optional local ref deletion.

#### Scenario: default archive roots stay unique across repeated local cleanup runs

- GIVEN an operator runs the default task-ref archive cleanup flow without an explicit archive root
- AND one earlier cleanup run in the same second already populated the default timestamped archive
  root under `preservation-<repo>`
- WHEN the next cleanup run starts
- THEN the runtime MUST allocate a distinct off-repo preservation batch root for the later run
- AND it MUST preserve the earlier archive payload instead of failing because the first batch root
  already exists
