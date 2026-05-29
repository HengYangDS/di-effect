# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth.

#### Scenario: active semantic reference keys use a prefix taxonomy

- GIVEN an active Markdown document is governed by semantic reference-key validation
- WHEN reference-style link definitions or reference-style link uses are evaluated
- THEN every accepted reference key MUST use `<prefix>-<meaning>`
- AND the allowed prefixes MUST be derived from `.config/tooling/repo/doc_native_markdown.toml`
- AND bare keys such as `[policy]` MUST be reported before merge even though they are not `[ref-N]`
