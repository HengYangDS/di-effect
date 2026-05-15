# Delta for data-platform

---

## ADDED Requirements

### Requirement: Quant Data-Platform Profile Proves Current Runtime Plans

The quant data-platform profile preset MUST bind current LTS support to repository-owned data and
orchestration runtime-plan proof commands and MUST label downstream data engines as outside the
local filesystem closure.

#### Scenario: quant apply runs data and orchestration proof commands

- GIVEN an operator renders `di-effect repo transition profile-template --scenario
  quant-data-platform`
- WHEN the resulting profile is run with `di-effect repo transition run --effect-level apply
  --filesystem-runtime`
- THEN the declared proof command MUST target current data pipeline and orchestration runtime-plan
  tests
- AND successful execution MUST write local evidence, Chronicle-ready event, and projection JSON
- AND the profile metadata MUST state that downstream target data engines are not executed by this
  closure

#### Scenario: quant preset remains a capability profile

- GIVEN the quant data-platform scenario is rendered
- WHEN its profile payload is inspected
- THEN it MUST select the `capability` rail and `data-pipeline` pack
- AND it MUST seed a quant-like pipeline subject, proof ids, and an evidence sink
- AND it MUST NOT claim current execution support for target schedulers, portals, warehouses,
  lineage systems, or model registries
