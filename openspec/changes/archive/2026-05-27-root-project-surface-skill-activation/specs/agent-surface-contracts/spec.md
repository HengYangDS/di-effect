# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Root Project Documentation Surfaces Resolve Through Skill Activation

Provider-discovered root project documentation surfaces MUST be covered by the skill activation
contract when they become tracked canonical knowledge surfaces.

#### Scenario: root changelog and contribution guide activate knowledge governance

- GIVEN root `CHANGELOG.md` or `CONTRIBUTING.md` is changed
- WHEN `di-effect control-plane check skill-activation --working-tree-scope` resolves active skills
- THEN `di-effect-knowledge-surface-governance` MUST cover the changed root path
- AND the path MUST NOT appear as an uncovered activation-contract issue

#### Scenario: required root project paths remain explicit

- GIVEN root project documentation surfaces are promoted to canonical tracked files
- WHEN `.config/tooling/repo/skill_activation_contracts.toml` declares required paths
- THEN `CHANGELOG.md` and `CONTRIBUTING.md` MUST be listed explicitly
- AND the activation contract MUST keep using existing skill owners instead of adding a new
  project-surface skill
