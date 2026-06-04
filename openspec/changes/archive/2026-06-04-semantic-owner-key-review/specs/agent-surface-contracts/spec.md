## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Stay Bounded To Tao Layers

Agent-facing harness analysis MUST expose a bounded surface map that classifies repository harness
surfaces by Tao layer and authority axis, names the canonical repository paths for each surface, and
keeps external harness analogues as reference evidence rather than repository authority. The
machine-readable authority map MUST name normative authority references as authority references, not
as owner fields.

#### Scenario: authority map names normative authority references without owner suffixes

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares the map authority block
- WHEN `di-effect repo check governance agent-harness-surface-map` validates the authority paths
- THEN the normative OpenSpec authority path MUST be keyed as `normative_authority_ref`
- AND the checker MUST NOT require or preserve a `normative_owner` key
