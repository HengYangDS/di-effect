# Delta for data-platform

---

## MODIFIED Requirements

### Requirement: Capability Pack Starts From Current Pipeline Lowering Path

The first LTS capability pack MUST build on the existing pipeline specification, IR emission, CAS
envelope, plan compilation, orchestration source compilation, and adapter projection path.

#### Scenario: capability pack metadata overlays remain object-valued

- GIVEN a current-LTS capability pack contract merges manifest metadata with caller metadata
- WHEN metadata overlays contain non-string values
- THEN the contract MUST preserve object-valued metadata rather than narrowing overlays to
  string-only payloads
- AND strict validation gates MUST be able to type-check the merge without changing provider,
  mutation, evidence, or target-backend execution support
