# document-lifecycle Delta

## MODIFIED Requirements

### Requirement: DocOS Registry IDs Stay Unique Across Concurrent Planning Moves

DocOS registry IDs MUST remain unique when concurrent documentation phases add new records in the
same domain.

#### Scenario: operations document IDs do not collide after rebases

- GIVEN operations blueprint documents and migrated operations documents are both registered
- WHEN registry validation checks document identity
- THEN every `DOC-OPS-*` ID MUST identify exactly one registry row
- AND generated DocOS catalog and fact ledger projections MUST reflect the repaired IDs

#### Scenario: guide document IDs do not collide after rebases

- GIVEN guide runbooks and guide reference matrices are both registered
- WHEN registry validation checks document identity
- THEN every `DOC-GUIDE-*` ID MUST identify exactly one registry row
- AND generated DocOS catalog and fact ledger projections MUST reflect the repaired IDs
