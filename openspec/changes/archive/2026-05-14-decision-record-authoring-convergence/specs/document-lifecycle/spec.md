## MODIFIED Requirements

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational decision artifacts from primary records, MUST keep
decision update mechanics under one authoring command surface, and MUST keep documentation quality
checks read-only unless a check explicitly operates on derived artifacts.

#### Scenario: decision authoring exposes complete lifecycle commands

- GIVEN an operator needs to create, supersede, archive, refresh, or audit ADR/DEC records
- WHEN the operator uses the canonical decision authoring surface
- THEN `di-effect docs decision create` MUST create primary records from the shared ADR/DEC schema
- AND `di-effect docs decision supersede` MUST update the supersession graph and archive the old
  record in one operation
- AND `di-effect docs decision archive` MUST move only already-superseded records
- AND `di-effect docs decision refresh` MUST synchronize generated ADR/DEC indexes and dependency
  maps
- AND `di-effect docs decision check` MUST run the complete ADR/DEC gate bundle without requiring
  callers to remember each individual quality command

### Requirement: Decision Record Family Governance

ADR and DEC decision-record families MUST use one shared family contract for governed layout,
generated artifact placement, and quality-gate coverage.

#### Scenario: ADR and DEC expose matching family surfaces

- GIVEN ADR and DEC primary record families under `docs/`
- WHEN `di-effect docs check quality decision-family-symmetry` validates the repository
- THEN each family MUST declare a landing README, accepted directory, archive directory, template
  directory, generated index, dependency map, and implementation link registry
- AND each family MUST use the same canonical decision frontmatter schema
- AND each family README and template MUST expose the same authoring command surface and required
  ADR/DEC quality gates
- AND family-local report directories such as `docs/adr/reports` MUST fail the gate

#### Scenario: decision boundary is mechanically checked

- GIVEN ADR and DEC primary records are present
- WHEN `di-effect docs check quality decision-boundary` validates the repository
- THEN ADR records MUST classify architecture, runtime, kernel, package, contract, or invariant
  authority
- AND DEC records MUST classify tooling, process, collaboration, command-plane, OpenSpec, registry,
  or operational authority
- AND DEC records MUST NOT declare ADR-only body metadata such as `Priority` or `Constraints`

#### Scenario: version-history tables are semantic rather than empty scans

- GIVEN governed documentation contains a `## Version History` section
- WHEN `di-effect docs check quality version-history` validates selected documentation
- THEN the check MUST parse Version History tables instead of reporting success from selection alone
- AND rows MUST use unique `major.minor` versions
- AND rows MUST be ordered newest-first by version and date
