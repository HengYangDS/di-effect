# Delta for OpenSpec Validation

______________________________________________________________________

## ADDED Requirements

### Requirement: Direct Capability Routing And Dynamic Facets Are Validated

Repository OpenSpec validation MUST treat direct capability selection as the normative routing contract and MUST validate optional proposal dynamic facet metadata against the tracked registry while preserving backward-compatible interpretation of archived legacy `via=` history.

#### Scenario: Modified capability routes directly by live capability name

- GIVEN an active change proposal modifies an existing capability
- WHEN repository OpenSpec validation evaluates the proposal
- THEN the capability bullet MUST name a live capability directly
- AND the active proposal MUST NOT require legacy `via=` metadata to resolve the owner

#### Scenario: Valid facet metadata passes

- GIVEN an active change proposal includes one or more `facet:<axis>=<value>` metadata entries on a capability bullet
- WHEN repository OpenSpec validation evaluates the proposal
- THEN every declared axis and value MUST resolve through the tracked dynamic facet registry
- AND the proposal remains valid when the facet metadata is consistent with the registry

#### Scenario: Archived legacy `via=` metadata remains interpretable for evidence

- GIVEN an archived proposal still contains grouped capability routing plus legacy `via=` metadata
- WHEN derived routing evidence evaluates proposal history
- THEN the historical entry MAY normalize through the legacy `via=` value when that value matches a current live capability name
- AND the repository MUST preserve current evidence continuity without keeping legacy grouped owners as live truth
