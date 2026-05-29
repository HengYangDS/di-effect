# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Active Reference Surfaces Use Semantic Link And Guideline Routes

Agent-facing rules and active repository reference documents MUST use semantic Markdown reference
keys and MUST keep guideline route steps bound to the declared taxonomy owner.

#### Scenario: guideline routes resolve to one declared taxonomy category

- GIVEN guideline route steps are declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `di-effect control-plane check guide` evaluates guideline taxonomy
- THEN every route target MUST already be classified by the same guideline taxonomy owner
- AND route targets MUST point to decision or reference material
- AND entrypoint, index, metadata, or unclassified guideline files MUST NOT own the decision route

#### Scenario: guideline route proof assertions track taxonomy-owned targets

- GIVEN a contract proof asserts a configured guideline route target
- WHEN the route target is loaded from `.config/tooling/repo/agent_guide_contract.toml`
- THEN the proof MUST assert the same decision or reference material path loaded by the policy
- AND it MUST NOT assert an index or entrypoint path as a compatibility fallback
