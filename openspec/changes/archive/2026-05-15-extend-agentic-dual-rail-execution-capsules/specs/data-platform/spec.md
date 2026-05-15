# Delta for data-platform

---

## MODIFIED Requirements

### Requirement: Quant Capability Profiles Stay Current-LTS And Target-Aware

Quant data-platform transition profiles MUST remain capability-rail profiles over declared data
pipeline subjects and proof/evidence closure until downstream provider adapters are explicitly
implemented.

#### Scenario: quant scenarios expose agentic capsule metadata

- GIVEN an operator renders a quant transition profile scenario
- WHEN the generated profile is inspected by an agent
- THEN metadata MUST expose the capability domain, data temporality when known, current adapter
  gate, and agentic context surface
- AND the metadata MUST not claim target data-engine execution in current LTS
