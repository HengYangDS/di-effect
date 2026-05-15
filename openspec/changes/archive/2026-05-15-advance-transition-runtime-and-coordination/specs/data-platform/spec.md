# data-platform Delta

## ADDED Requirements

### Requirement: Quant Data-Platform Profile Preset Stays On Current LTS Semantics

The profile template surface MUST offer a quant data-platform scenario that lowers through the
current data-pipeline capability pack without claiming unimplemented target backends.

#### Scenario: quant scenario selects the data-pipeline pack

- GIVEN an operator asks for `di-effect repo transition profile-template --scenario
  quant-data-platform`
- WHEN the profile template is rendered
- THEN it MUST select the `data-pipeline` capability pack
- AND it MUST seed a quant-like pipeline subject, proof id, and evidence sink
- AND the metadata MUST state that target backends remain downstream rather than current support
