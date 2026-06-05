## MODIFIED Requirements

### Requirement: Assembly-Internal Dependency Policies Bind To Typed Module Identities

The repository MUST bind assembly-internal dependency contract rows to RepoOS `Module` IDs plus
owned path sets, and every same-assembly import target evaluated by strict publication proof MUST
resolve to exactly one module scope.

#### Scenario: strict publication proof sees newly extracted helper modules

- GIVEN a helper module is extracted inside an existing module ownership boundary
- WHEN strict publication proof evaluates same-assembly module imports that target the helper
- THEN `module_dependency_contracts.toml` MUST classify the helper path under the existing owner
  scope
- AND the repair MUST add only the concrete allowed dependency edge required by canonical helper
  imports when validation exposes a real dependency direction
