# Delta for data-platform

---

## ADDED Requirements

### Requirement: Data Platform Support Claims Separate Current Reality From Target Design

Data-platform and quant-platform documentation MUST distinguish current implementation reality,
active program sequencing, selected target design, and archive-only evidence before claiming support
for tools, runtimes, package topology, or platform centers.

#### Scenario: selected target centers are not current support claims

- GIVEN a target design selects SeaTunnel, OpenMetadata, Pants, Dagger, Python `>=3.12`, or another
  future platform center
- WHEN current-epoch docs, CLI output, or implementation plans describe repository support
- THEN the claim MUST state whether the center is current-active, program-active, target-design, or
  absent
- AND target-design selections MUST NOT be presented as implemented support until tracked code, tool
  surfaces, and proof lanes exist

#### Scenario: gap registers bind target ambition to current code evidence

- GIVEN a data-platform target is stronger than current implementation reality
- WHEN maintainers plan a landing slice
- THEN the plan MUST name the current code surface that will be extended
- AND it MUST name the missing proof or runtime surface that keeps the target from being current
  support
- AND it MUST preserve the current current runtime line constraint until a gate changes it

### Requirement: Quant Platform Capability Lowers Through Repo-Owned Semantics First

The quant platform capability rail MUST lower through repo-owned contracts, IR, pipeline specs,
compiled sources, and evidence before projecting into external tools, portals, schedulers, or
warehouse runtimes.

#### Scenario: vendor runtimes stay downstream

- GIVEN a quant data workflow is authored for ingestion, PIT, quality, lineage, metadata, serving,
  or publication
- WHEN the workflow is compiled or projected
- THEN repo-owned semantic artifacts MUST define the meaning before any vendor runtime or portal is
  treated as an owner
- AND external schedulers, metadata portals, warehouses, lineage tools, and dashboards MUST remain
  adapters, projections, execution shells, or evidence sinks

#### Scenario: current data/orchestration path is the first capability reference implementation

- GIVEN a new capability-pack design needs a concrete implementation pattern
- WHEN maintainers choose the first reference path
- THEN the existing `PipelineSpec`, pipeline/query IR, CAS envelope, compiled orchestration source,
  and adapter contract SHOULD be used before inventing a generic capability framework
- AND new capability abstractions MUST NOT bypass the existing data/orchestration gold path without
  a documented code and docs rationale

#### Scenario: quant platform support is capability-pack support before vendor-platform support

- GIVEN a quant platform scenario needs ingestion, PIT construction, quality checks, lineage,
  serving, publication, or audit
- WHEN current-epoch support is described or implemented
- THEN the support claim MUST name the repo-owned capability pack, spec, IR, compiled source, proof,
  and evidence path first
- AND external engines, portals, schedulers, warehouses, and metadata systems MUST remain downstream
  projections until tracked adapters and proof lanes make them current-active support
