# Delta for layer-direction

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Five-Layer Architecture

The system MUST reserve `layer` terminology for accepted semantic layers inside `di-effect-core` and MUST express repo-wide dependency direction through typed asset-kind and surface-role relations rather than through one package-tier chain.

#### Scenario: Core semantic layers remain explicit

- GIVEN a dependency rule inside `di-effect-core`
- WHEN maintainers evaluate layer direction
- THEN the rule MUST use the accepted Layer 0-4 semantic model from ADR-002
- AND repo-wide package or tool surfaces MUST NOT redefine those semantic layers

#### Scenario: Repo-wide direction is validated through typed relations

- GIVEN a dependency between a package assembly, proof surface, action script, environment shell, or generated view
- WHEN repository policy evaluates that dependency
- THEN it MUST resolve the source and target through declared asset kinds and surface roles
- AND the policy MUST NOT require both paths to fit a single global tier ladder

______________________________________________________________________

## RENAMED Requirements

### Requirement: Five-Layer Architecture

- FROM: Five-Layer Architecture
- TO: Layer Terminology Stays Core-Semantic
