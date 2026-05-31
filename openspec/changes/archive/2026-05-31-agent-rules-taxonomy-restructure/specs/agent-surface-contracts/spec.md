# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth. Rules-root closed lookup
taxonomies MUST project from the guide contract owner when they encode authority order, rule kernel
fields, coverage axes, header grammar, placement taxonomy, or entrypoint rows. Agent-guide closed
lookup taxonomies MUST project from the same guide contract owner when they encode authority order,
required-reading rows, or agent rule surface taxonomy rows.

#### Scenario: agent rule surface taxonomy projects from the guide contract owner

- GIVEN the agent rule taxonomy is declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `rules/agents/agents.md` renders agent rule surface taxonomy content
- THEN that section MUST be a bounded docs auto-block projection
- AND the projection MUST derive from configured agent rule taxonomy role rows rather than a
  hand-maintained Markdown table
- AND docs auto-block validation MUST report drift before merge when the rendered agent guide no
  longer matches the taxonomy owner

#### Scenario: agent rule physical taxonomy mirrors the taxonomy owner

- GIVEN the agent rule taxonomy declares entrypoint, protocol, and directive path categories in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN live Markdown documents are stored under `rules/agents/`
- THEN every agent rule document MUST belong to exactly one declared category
- AND protocol documents MUST live under `rules/agents/protocol/`
- AND directive documents MUST live under `rules/agents/directives/`
- AND support rule documents MUST NOT remain directly under `rules/agents/`
- AND compatibility redirect documents at retired flat support paths MUST NOT be required for
  closeout
