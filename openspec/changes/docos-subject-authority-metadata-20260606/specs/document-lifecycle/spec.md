# document-lifecycle Delta

## MODIFIED Requirements

### Requirement: DocOS Registry Preserves Subject Authority Metadata

The DocOS registry MUST preserve optional subject-authority relation metadata as registry-owned
document metadata, and generated discovery artifacts MUST treat those fields as projections rather
than independent authority.

#### Scenario: registry sync preserves relation metadata

- GIVEN a document row in `docs/_meta/registry.toml` declares non-empty `subject`, `canonical_for`,
  `derived_from`, `supersedes`, `superseded_by`, or `evidence_refs` fields
- WHEN DocOS registry synchronization reconciles current Markdown files with existing registry rows
- THEN the synchronized row MUST preserve those non-empty relation fields
- AND absent or empty optional relation fields MAY be omitted from the synchronized row

#### Scenario: registry rendering keeps relation fields optional

- GIVEN a synchronized registry document row contains optional relation list fields
- WHEN the registry TOML renderer emits `docs/_meta/registry.toml`
- THEN list relation fields MUST be rendered as TOML arrays
- AND absent or empty optional relation fields MUST NOT be emitted as empty string fields

#### Scenario: generated artifacts project registry relation metadata

- GIVEN a registry document row includes subject-authority relation fields
- WHEN DocOS catalog or machine-doc manifest artifacts are generated
- THEN the generated entry SHOULD include those relation fields for discovery
- AND the generated artifact MUST remain a derived view of the registry rather than a new source of
  truth
