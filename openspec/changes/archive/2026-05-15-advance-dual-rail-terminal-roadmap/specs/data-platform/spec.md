# Delta for data-platform

---

## ADDED Requirements

### Requirement: Quant Capability Profiles Stay Current-LTS And Target-Aware

The data-platform capability rail MUST provide profile presets for current quant examples while
clearly separating current local proof/evidence support from P312 target-engine support.

#### Scenario: quant scenario presets compile into capability transition profiles

- GIVEN an operator selects a supported quant capability scenario
- WHEN the transition profile template command renders the profile
- THEN the profile MUST select the capability rail, the current data-pipeline pack, scenario
  subject refs, proof ids, command refs, evidence sink refs, and observe/advise interventions
- AND its metadata MUST identify current support as profile-driven planning plus local proof/evidence
  closure

#### Scenario: target platform metadata is not an execution claim

- GIVEN a quant scenario includes target-domain metadata
- WHEN the profile is rendered
- THEN target-domain metadata MUST remain descriptive
- AND provider or target engine execution MUST remain downstream of current-LTS transition planning
