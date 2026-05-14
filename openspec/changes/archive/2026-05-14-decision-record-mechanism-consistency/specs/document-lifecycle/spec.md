# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational decision artifacts from primary records, MUST keep
decision update mechanics under one authoring command surface, and MUST keep documentation quality
checks read-only unless a check explicitly operates on derived artifacts.

#### Scenario: decision record templates share the governed authoring contract

- GIVEN ADR and DEC template files exist under their family `templates/` directories
- WHEN `di-effect docs check quality decision-family-symmetry` runs
- THEN each family MUST expose its canonical template file
- AND template sample record identifiers MUST use the real three-digit shape such as `ADR-000` or
  `DEC-000`
- AND the body metadata block immediately after the template H1 MUST appear in the canonical family
  order
- AND ADR-specific metadata fields MUST remain registered as ADR-only extensions
- AND template drift MUST fail before a copied template can create inconsistent primary records

#### Scenario: decision authoring commands converge body metadata order

- GIVEN an ADR or DEC is created or semantically updated through `di-effect docs decision`
- WHEN the command writes the primary record
- THEN the body metadata block MUST place `Record Review Date` after `Decision Change Date`
- AND `Decision Version`, `Decision Change Date`, and `Record Review Date` MUST remain distinct
  lifecycle clocks
- AND update operations MUST preserve semantic ledger history while normalizing metadata order
