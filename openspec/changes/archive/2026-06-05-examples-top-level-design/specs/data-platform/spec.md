## MODIFIED Requirements

### Requirement: External Quant Fixture Demonstrates Current Observe/Advise Support

The data-platform examples MUST include a tracked external project profile fixture under the
canonical examples topology that proves the current LTS observe/advise governance boundary over a
quant-like subject without claiming target backend support.

#### Scenario: tracked external profile runs through Gate A

- GIVEN the tracked external runtime profile fixture under
  `examples/data_platform/governance/external_runtime_profile/`
- WHEN the fixture is copied into a temporary external project and run with
  `di-effect repo governance external-run --filesystem-runtime`
- THEN the runtime MUST produce a successful Gate A payload
- AND the payload MUST identify the quant-like subject ids
- AND the payload MUST include filesystem evidence refs
- AND mutation MUST remain unsupported and not executed

#### Scenario: target data-platform design stays behind its activation gate

- GIVEN extraction corpus material names P312, SeaTunnel, OpenMetadata, Pants, Dagger, or other
  target backend roles
- WHEN current LTS examples, specs, or runtime output describe support
- THEN they MUST treat that material as target design or proof obligation unless tracked adapters
  and validation make it current support
- AND the current fixture MUST prove only profile-driven observe/advise governance over local files
  and explicit proof commands
