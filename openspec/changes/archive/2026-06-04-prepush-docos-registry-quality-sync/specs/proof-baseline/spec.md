## MODIFIED Requirements

### Requirement: Quality Inventory Coverage Resolves Through Canonical Proof Entry Points

The quality tooling inventory MUST converge to zero uncovered scripts by modeling coverage through
canonical proof and operator entry surfaces, including policy steps, tracked justfile entrypoints,
tracked CI template commands, the runbook registry CLI inventory block, and compatibility wrappers
that delegate to already-covered proof or operator lanes.

#### Scenario: full quality inventory projection stays synchronized before publication

- GIVEN command-plane, policy-catalog, proof-lane, or runbook changes alter the covered quality
  surface graph
- WHEN full policy validates generated proof inventory projections before protected branch
  publication
- THEN `docs/_generated/quality_tooling_inventory.md` MUST match the output of
  `di-effect repo quality-inventory generate`
- AND the sidecar inventory artifact MUST match the same generation run
- AND protected branch publication MUST fail until the tracked quality inventory projection is
  synchronized
