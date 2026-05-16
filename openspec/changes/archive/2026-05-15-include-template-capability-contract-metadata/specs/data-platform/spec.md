# Delta for data-platform

---

## MODIFIED Requirements

### Requirement: Quant Data-Platform Profile Preset Stays On Current LTS Semantics

The profile template surface MUST offer a quant data-platform scenario that lowers through the
current data-pipeline capability pack without claiming unimplemented target backends.

#### Scenario: generated capability profiles carry contract metadata

- GIVEN an operator renders a shared transition profile for a current capability pack
- WHEN the generated profile metadata is inspected
- THEN it MUST include the selected capability contract id
- AND it MUST include the runtime-plan boundary, required profile fields, optional profile fields,
  current LTS closure, and downstream boundaries
- AND this metadata MUST NOT imply provider execution, provider persistence, mutation, or target
  backend support
