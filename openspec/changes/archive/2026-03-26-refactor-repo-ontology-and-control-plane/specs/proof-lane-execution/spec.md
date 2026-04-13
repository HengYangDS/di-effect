# Delta for proof-lane-execution

______________________________________________________________________

## ADDED Requirements

### Requirement: Repo Proof Surfaces Are Typed And Composable

The repository MUST classify tests, examples, scripts, and tools through explicit proof-surface contracts so proof lanes compose from declared `ProofSet`, `Narrative`, `Action`, and `EnvironmentShell` roles rather than from auxiliary-directory assumptions alone.

#### Scenario: Proof planning uses declared surface roles

- GIVEN a change touches files under `tests/`, `examples/`, `scripts/`, or `tools/`
- WHEN a proof lane is selected or generated
- THEN the planner MUST resolve the touched surfaces through their declared proof, narrative, action, or environment roles
- AND the lane MUST NOT treat those directories as undifferentiated auxiliary residue

#### Scenario: Runtime shells participate in retained proof

- GIVEN a proof drill depends on a tool runtime or container shell
- WHEN the lane composes validation steps
- THEN the environment shell MUST contribute explicit runtime and evidence edges
- AND the retained evidence MUST show which shell proved which realization surface
