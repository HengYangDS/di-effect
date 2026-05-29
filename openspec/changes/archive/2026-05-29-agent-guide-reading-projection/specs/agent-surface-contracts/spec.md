# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth. Rules-root closed lookup
taxonomies MUST project from the guide contract owner when they encode authority order, rule kernel
fields, coverage axes, header grammar, placement taxonomy, or entrypoint rows. Agent-guide closed
lookup taxonomies MUST project from the same guide contract owner when they encode authority order
or required-reading rows.

#### Scenario: agent guide reading taxonomies project from the guide contract owner

- GIVEN the agent-guide authority and required-reading rows are declared in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `rules/agents/agents.md` renders authority order or required-reading content
- THEN those sections MUST be bounded docs auto-block projections
- AND the projections MUST derive from the guide contract owner rather than hand-maintained Markdown
  lists
- AND docs auto-block validation MUST report drift before merge when the rendered agent-guide
  reading blocks no longer match the guide contract owner
