# Delta for quality

______________________________________________________________________

## ADDED Requirements

### Requirement: Skill Interface Contract Stays Backend-Neutral

Quality gates MUST verify that tracked skill machine interfaces, registry entries, and
generated inventories use the backend-neutral canonical interface path.

#### Scenario: Registry or skill path reintroduces a backend-specific canonical filename

- GIVEN a tracked skill interface or registered machine-document path uses `agents/openai.yaml` or another backend-named canonical filename
- WHEN the backend-neutrality and machine-document checks run
- THEN validation MUST fail
- AND the failure MUST identify the offending skill path or registry entry

#### Scenario: Neutral skill interfaces remain machine-validated

- GIVEN a tracked skill publishes `skills/<skill>/agents/interface.yaml`
- WHEN machine-document schema, sidecar, and manifest checks run
- THEN the interface file and sidecar MUST validate successfully
- AND generated inventories MUST include the neutral path
