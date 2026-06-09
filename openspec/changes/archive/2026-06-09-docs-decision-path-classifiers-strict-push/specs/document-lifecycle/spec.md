## MODIFIED Requirements

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational and machine-readable decision artifacts from primary
records and the tracked decision-family registry, MUST keep decision update mechanics under one
authoring command surface, and MUST keep documentation quality checks read-only unless a check
explicitly operates on derived artifacts.

#### Scenario: decision path classifiers use canonical decision roots

- GIVEN repository tooling classifies governed docs SSOT paths or task closeout decision surfaces
- WHEN it evaluates ADR or DEC family paths
- THEN the governed docs SSOT prefixes MUST include `docs/decisions/adr/` and
  `docs/decisions/dec/`
- AND task closeout primary-record classification MUST recognize records only under canonical
  `docs/decisions/<family>/{accepted,archive}/<family>-NNN-*.md` roots
- AND retired top-level `docs/adr/` or `docs/dec/` roots MUST NOT remain canonical classifier
  outputs
