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
required-reading rows, agent rule surface taxonomy rows, or host wrapper rule projection rows.

#### Scenario: AI Assistant rules are closed host projections

- GIVEN live Markdown documents exist under `.aiassistant/rules/`
- WHEN `di-effect control-plane check guide` evaluates the repository
- THEN every AI Assistant rule document MUST belong to exactly one declared host projection category
- AND the category membership MUST derive from `.config/tooling/repo/agent_guide_contract.toml`
- AND every projected rule MUST carry host-expected `apply: always` frontmatter
- AND every projected rule MUST point back to canonical repo instructions rather than claiming
  `.aiassistant` as repository truth
- AND retired Python 3.6 compatibility guidance MUST be rejected before merge

#### Scenario: AI Assistant rule taxonomy projects from the guide contract owner

- GIVEN the AI Assistant rule projection taxonomy is declared in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `.aiassistant/rules/README.md` renders host projection role content
- THEN that section MUST be a bounded docs auto-block projection
- AND the projection MUST derive from configured AI Assistant role rows rather than a
  hand-maintained Markdown list
- AND docs auto-block validation MUST report drift before merge when the rendered wrapper README no
  longer matches the guide contract owner
