# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth.

#### Scenario: rules Markdown classification is mutually exclusive

- GIVEN a live Markdown document exists under `rules/`
- WHEN `di-effect control-plane check guide` evaluates the repository
- THEN the document MUST belong to at most one of the base rule entrypoint, declared `rule_surface`,
  or `rule_contracts.path_globs` categories
- AND overlapping classification MUST be reported as a guide contract issue before merge
- AND the checker MUST derive category membership from
  `.config/tooling/repo/agent_guide_contract.toml` rather than a second rules registry
