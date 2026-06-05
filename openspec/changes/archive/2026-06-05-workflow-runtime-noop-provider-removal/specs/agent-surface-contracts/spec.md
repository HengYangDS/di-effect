## MODIFIED Requirements

### Requirement: Provider-Neutral Agent Defaults

Tracked backend-neutral agent defaults MUST live with the shared agent surface contract rather than
with control-plane state or provider boundaries.

#### Scenario: Agentic workflow runtime provider resolution fails closed

- GIVEN agentic workflow tooling resolves a runtime provider for the selected work provider
- WHEN the work provider has no native runtime and no explicit supported runtime override is
  supplied
- THEN it MUST fail with a configuration error
- AND it MUST NOT route execution through a no-op runtime provider
