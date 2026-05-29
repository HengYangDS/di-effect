# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth.

#### Scenario: active rules surfaces use semantic Markdown reference keys

- GIVEN an active Markdown document is a root agent entrypoint, a live `rules/` document, or
  `skills/README.md`
- WHEN semantic Markdown reference-label validation evaluates reference-style link definitions or
  reference-style link uses for that configured surface
- THEN generic placeholder keys such as `[ref-1]` MUST be reported before merge
- AND the allowed scope and generic key patterns MUST be derived from
  `.config/tooling/repo/doc_native_markdown.toml`
- AND historical or non-scoped Markdown documents MUST NOT be blocked by this active-surface rule
