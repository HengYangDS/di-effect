# Delta for document-lifecycle

---

## MODIFIED Requirements

### Requirement: DocOS Registry Preserves Subject Authority Metadata

The DocOS registry MUST preserve optional subject-authority relation metadata as registry-owned
document metadata, and generated discovery artifacts MUST treat those fields as projections rather
than independent authority.

#### Scenario: registry sync merges relation metadata into document rows

- GIVEN an existing registry row contains relation metadata and base document fields
- WHEN DocOS registry synchronization builds the emitted document row from filesystem inventory
- THEN preserved relation metadata MUST be merged into the same row as base fields such as `doc_id`,
  `path`, `type`, `owner`, `review_after`, and `notes`
- AND the merge MUST remain compatible with static validation of document row mappings
