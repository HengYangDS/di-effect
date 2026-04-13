# Document Lifecycle Specification Delta

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Document Lifecycle

Every document under [`docs/`](../../../../../../docs/README.md) MUST publish `Status`, `Reference map`,
and freshness metadata. Ordinary governed docs MUST use `Last Updated`; ADR records MAY satisfy the
freshness field with `Last Updated`, `Date`, or `Updated`.

#### Scenario: governed SSOT docs require reference map metadata

- GIVEN a governed SSOT document under [`docs/`](../../../../../../docs/README.md)
- WHEN [`scripts/checks/check_ssot_metadata.py`](../../../../../../scripts/checks/check_ssot_metadata.py)
  validates the file
- THEN the document MUST expose `Status` and `Reference map` metadata after the H1
- AND non-ADR docs MUST expose `Last Updated`

#### Scenario: governed SSOT metadata uses one parser-stable block

- GIVEN a governed SSOT document under [`docs/`](../../../../../../docs/README.md)
- WHEN [`scripts/checks/check_ssot_metadata.py`](../../../../../../scripts/checks/check_ssot_metadata.py)
  validates the file
- THEN the first non-blank lines after the H1 MUST form one contiguous metadata block
- AND each metadata entry MUST use a top-level single-line `- **Key**:` bullet
- AND the metadata block MUST end before body paragraphs, tables, code fences, or ordinary body
  bullet lists

#### Scenario: ADR metadata accepts tracked freshness aliases

- GIVEN an ADR record under `docs/adr/accepted/`, `docs/adr/archive/`, or legacy
  `docs/ssot/adr/`
- WHEN the SSOT metadata proof validates the file
- THEN `Last Updated`, `Date`, or `Updated` MAY satisfy the freshness requirement
- AND `Reference map` MUST still remain required
