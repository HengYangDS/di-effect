## MODIFIED Requirements

### Requirement: Neutral Skill Interface Contract

Tracked repository skills MUST publish one backend-neutral canonical machine interface that any
supported backend can consume.

#### Scenario: quality-gate skill prefers cached policy profiles

- GIVEN the repository exposes named cached policy profiles through the command plane
- WHEN quality-gate skill guidance or proof closure commands describe changed-scope policy
  validation
- THEN they SHOULD prefer `di-effect policy run --profile fast-cached --working-tree-scope`
- AND raw `--mode fast` guidance SHOULD be framed as a fallback or profile-diagnosis surface
- WHEN hardened full-policy closure is required
- THEN guidance SHOULD prefer `di-effect policy run --profile full-cached`
