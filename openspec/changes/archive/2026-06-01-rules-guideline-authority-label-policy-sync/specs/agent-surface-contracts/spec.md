## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth. Rules-root closed lookup
taxonomies MUST project from the guide contract owner when they encode authority order, rule kernel
fields, coverage axes, header grammar, placement taxonomy, or entrypoint rows. Agent-guide closed
lookup taxonomies MUST project from the same guide contract owner when they encode authority order,
required-reading rows, agent rule surface taxonomy rows, or host wrapper rule projection rows. Agent
activation surfaces checked by the guide contract MUST reuse the native Markdown semantic
reference-label runtime for generic labels, semantic reference keys, and configured authority-target
labels.

#### Scenario: guide-contract authority labels are covered by canonical target policy

- GIVEN `.config/tooling/repo/agent_guide_contract.toml` declares authority rows, required-reading
  rows, placement rows, or role rows with a target path and visible label
- WHEN `di-effect control-plane check guide` evaluates the repository
- THEN every declared target/label pair MUST be present in
  `.config/tooling/repo/doc_native_markdown.toml` canonical target-label policy
- AND missing target rows or missing labels for an existing target MUST be reported before merge
- AND the checker MUST reuse the shared native Markdown reference-label policy rather than adding a
  guide-local link-label registry
