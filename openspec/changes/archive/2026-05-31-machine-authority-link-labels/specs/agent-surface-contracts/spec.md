# Delta for agent-surface-contracts

---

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

#### Scenario: machine-readable authority targets use semantic role labels

- GIVEN active agent and rules entrypoints link to machine-readable authority targets such as the
  tracked agent manifest or active directive payload
- WHEN `di-effect control-plane check guide` evaluates those surfaces
- THEN those targets MUST have configured canonical visible labels in
  `.config/tooling/repo/doc_native_markdown.toml`
- AND raw JSON path labels for those targets MUST be reported before merge
- AND the check MUST reuse the shared native Markdown reference-label runtime
