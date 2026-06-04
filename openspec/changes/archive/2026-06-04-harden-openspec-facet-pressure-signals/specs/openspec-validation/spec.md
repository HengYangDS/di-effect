# Delta for openspec-validation

---

## ADDED Requirements

### Requirement: Routing Signals Report Facet Pressure

Repository OpenSpec routing-signal evidence MUST publish profile-aware facet pressure diagnostics
from valid proposal facet metadata without changing direct capability ownership semantics.

#### Scenario: valid facet outside decision axes is reported

- GIVEN a proposal route resolves to one live capability
- AND the proposal uses a valid dynamic facet axis
- AND the capability profile does not declare that axis in `decision_axes`
- WHEN `di-effect repo openspec routing-signals` builds its evidence payload
- THEN the payload MUST report the capability, axis, proposal path, and entry count as facet
  pressure
- AND the route MUST remain resolved to the original live capability

#### Scenario: valid facet value outside recommendations is reported

- GIVEN a proposal route resolves to one live capability
- AND the proposal uses a valid dynamic facet axis and value
- AND the capability profile does not list that value under `recommended_facets`
- WHEN `di-effect repo openspec routing-signals` builds its evidence payload
- THEN the payload MUST report the capability, axis, value, proposal path, and entry count as facet
  pressure
- AND the diagnostic MUST remain advisory rather than a validation failure

#### Scenario: unused declared facet axes stay visible

- GIVEN the tracked facet registry declares one or more dynamic facet axes
- WHEN routing-signal evidence is generated
- THEN the payload MUST identify declared axes that have no usage in scanned proposal history
- AND those unused axes MUST remain review signals rather than automatic registry deletions
