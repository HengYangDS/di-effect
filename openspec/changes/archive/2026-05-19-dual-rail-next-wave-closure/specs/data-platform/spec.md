# Delta for data-platform

---

## MODIFIED Requirements

### Requirement: Capability Pack Starts From Current Pipeline Lowering Path

The first LTS capability pack MUST build on the existing pipeline specification, IR emission, CAS
envelope, plan compilation, orchestration source compilation, and adapter projection path.

#### Scenario: capability contracts expose runtime-plan registries

- GIVEN a current-LTS capability pack contract is projected
- WHEN the contract is emitted through catalog, readiness, template, or profile-check surfaces
- THEN it MUST include a runtime-plan registry with boundary, lowering refs, subject kinds, contract
  ids, proof ids, evidence sink refs, and current-LTS closure
- AND the registry MUST state that provider execution and target backend execution are not current
  support

#### Scenario: capability contracts expose composition graph refs

- GIVEN a current-LTS capability pack contract is projected
- WHEN the contract is emitted
- THEN it MUST include a compact composition graph over capability pack, transition profile, runtime
  plan, proof set, evidence sink, and downstream boundary nodes
- AND the graph MUST expose composition refs, validation refs, runtime-plan lowering refs, and
  downstream boundaries without executing providers or target backends

### Requirement: Quant Data-Platform Profile Proves Current Runtime Plans

The quant data-platform profile presets MUST bind current LTS support to repository-owned data and
orchestration runtime-plan proof commands and MUST label downstream data engines as outside the
local filesystem closure.

#### Scenario: quant observe-advise emits advice refs without target backend execution

- GIVEN the quant data-platform profile selects the current data-pipeline capability pack
- WHEN it runs through explicit local filesystem advise closure
- THEN the run MUST produce bounded workcell advice refs and an advice card
- AND provider execution, mutation, and target data-engine execution MUST remain unsupported
  current-LTS behavior

### Requirement: Data Platform Support Claims Separate Current Reality From Target Design

Data-platform and quant-platform documentation MUST distinguish current implementation reality,
active program sequencing, selected target design, and archive-only evidence before claiming support
for tools, runtimes, package topology, or platform centers.

#### Scenario: post-LTS backend activation remains machine-readable but deferred

- GIVEN readiness or execution capsules mention target backend activation
- WHEN current-LTS support is described
- THEN post-LTS backend activation MUST be represented as a deferred boundary with prerequisites and
  report refs
- AND the payload MUST NOT claim current support for provider execution, target data engines, target
  schedulers, metadata portals, lineage systems, or model registries
