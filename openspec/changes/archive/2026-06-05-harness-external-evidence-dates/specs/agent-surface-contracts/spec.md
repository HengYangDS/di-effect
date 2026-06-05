# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Stay Bounded To Tao Layers

Agent-facing harness analysis MUST expose a bounded surface map that classifies repository harness
surfaces by Tao layer and authority axis, names the canonical repository paths for each surface, and
keeps external harness analogues as reference evidence rather than repository authority. The
machine-readable authority map MUST name normative authority references as authority references, not
as owner fields.

#### Scenario: external harness references carry observed dates

- GIVEN the harness map cites external projects or protocols such as OpenSpec upstream, Spec Kit,
  Superpowers, or MCP
- WHEN `di-effect repo check governance agent-harness` validates those references
- THEN each external reference row MUST carry an `observed_date`
- AND the observed date MUST use `YYYY-MM-DD`
- AND the check MUST NOT fetch remote references during local validation
