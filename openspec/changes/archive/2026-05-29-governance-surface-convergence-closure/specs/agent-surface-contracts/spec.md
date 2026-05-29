# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Active Reference Surfaces Use Semantic Link And Guideline Routes

Agent-facing rules and active repository reference documents MUST use semantic Markdown reference
keys and MUST keep guideline route steps bound to the declared taxonomy owner.

#### Scenario: config and reference docs reject ordinal reference keys

- GIVEN an active Markdown document under `.config/` or `docs/guides/reference/`
- AND the path is not archived historical evidence
- WHEN semantic Markdown reference-label validation evaluates reference-style link uses or
  definitions for that configured surface
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND accepted keys MUST use the configured `<prefix>-<meaning>` taxonomy from
  `.config/tooling/repo/doc_native_markdown.toml`
- AND visible role labels such as `source` or `reference` MUST still be rejected when they hide the
  target role

#### Scenario: guideline routes resolve to one declared taxonomy category

- GIVEN guideline route steps are declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `di-effect control-plane check guide` evaluates guideline taxonomy
- THEN every route target MUST already be classified by the same guideline taxonomy owner
- AND route targets MUST point to decision or reference material
- AND entrypoint, index, metadata, or unclassified guideline files MUST NOT own the decision route
