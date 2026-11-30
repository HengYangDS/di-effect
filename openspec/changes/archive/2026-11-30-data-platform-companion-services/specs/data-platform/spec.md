## MODIFIED Requirements

### Requirement: Data Platform Support Claims Separate Current Reality From Target Design

Data-platform and quant-platform documentation MUST distinguish current implementation reality,
active program sequencing, selected target design, and archive-only evidence before claiming support
for tools, runtimes, package topology, or platform centers.

#### Scenario: selected target centers are not current support claims

- GIVEN a target design selects SeaTunnel, Pants, Dagger, Python `>=3.12`, or another future platform
  center
- WHEN current-epoch docs, CLI output, or implementation plans describe repository support
- THEN the claim MUST state whether the center is current-active, program-active, target-design, or
  absent
- AND target-design selections MUST NOT be presented as implemented support until tracked code, tool
  surfaces, and proof lanes exist

#### Scenario: OpenMetadata is current support with its proof

- GIVEN the governance package registers tables in OpenMetadata and a service test creates a table,
  sends a lineage event and reads both back from a real OpenMetadata server
- WHEN docs or implementation plans describe OpenMetadata
- THEN they MAY present it as current support for the data map and as a lineage receiver
- AND they MUST name the server release that the service test runs

#### Scenario: gap registers bind target ambition to current code evidence

- GIVEN a data-platform target is stronger than current implementation reality
- WHEN maintainers plan a landing slice
- THEN the plan MUST name the current code surface that will be extended
- AND it MUST name the missing proof or runtime surface that keeps the target from being current
  support
- AND it MUST preserve the current Python 3.12 epoch constraint until a gate changes it

#### Scenario: quant platform target material remains deferred evidence

- GIVEN archived extraction, blueprint, or target-topology material names P312, SeaTunnel, Pants,
  Dagger, or other target data-platform roles
- WHEN current Python 3.12 support is described
- THEN those references MUST remain target evidence or proof obligations
- AND current data-platform guides or runtime commands MUST NOT present those roles as active LTS
  support

#### Scenario: post-LTS backend activation remains machine-readable but deferred

- GIVEN readiness or execution capsules mention target backend activation
- WHEN current-LTS support is described
- THEN post-LTS backend activation MUST be represented as a deferred boundary with prerequisites and
  topology or proof refs
- AND the payload MUST NOT claim current support for provider execution, target data engines, target
  schedulers, metadata portals, lineage systems, or model registries

#### Scenario: historical target evidence does not feed epoch readiness

- GIVEN archived extraction evidence contains deferred P312, Rust, data-platform, provider, or
  target-backend material
- WHEN Python 3.12 epoch readiness is emitted
- THEN the readiness payload MUST depend on runtime floor, upper-bound, and compatibility-boundary
  facts rather than extraction corpus packs
- AND it MUST NOT claim current provider execution, target data-engine execution, or active
  data-platform backend support until a governed owner task implements and proves those adapters
