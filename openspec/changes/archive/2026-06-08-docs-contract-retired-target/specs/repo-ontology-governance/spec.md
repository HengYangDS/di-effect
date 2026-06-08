## ADDED Requirements

### Requirement: Retired-Term Active Targets Follow Current Files

Retired-term active-scope policy targets MUST follow current tracked authority files when planning
surfaces move.

#### Scenario: moved planning cutover target uses archived planning index

- GIVEN the planning cutover index has moved out of `docs/planning/cutover/README.md`
- WHEN `.config/tooling/repo/meta/vocabulary.toml` declares retired-term active-scope target paths
- THEN the policy MUST point at the current tracked planning archive index
- AND maintainers MUST NOT recreate the removed planning cutover README as a compatibility target
