## ADDED Requirements

### Requirement: Design-Prep Docs Metadata Residue Closes Through Validated Metadata Decisions

Tracked design-prep resolution decisions MUST absorb docs collection metadata only when retained
entries resolve to existing current documents, and MUST reject retained redirect metadata when its
targets are not valid in current `dev`.

#### Scenario: valid retained collection entries are absorbed selectively

- GIVEN retained design-prep collection metadata references a mix of existing and missing current
  documents
- WHEN the current metadata absorbs that retained design fact
- THEN only entries whose target documents exist in current `dev` MUST be added
- AND missing retained entries MUST remain evidence-only
- AND generated DocOS catalog output MUST be synchronized from the updated metadata

#### Scenario: invalid retained redirect table is rejected

- GIVEN retained design-prep redirect metadata contains route targets that do not exist in current
  `dev`
- WHEN tracked exact-path resolutions classify the retained redirect metadata with decision
  `rejected`
- THEN terminal accounting MUST convert that path to `closed_rejected`
- AND current redirect metadata MUST remain authoritative
