# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Archived Planning Micro-Fragments May Compress Into Evidence Ledgers

Archived planning packet compression MUST preserve evidence, redirectability, and current authority
boundaries. Packet families MAY compress small historical fragment files into one retained evidence
ledger.

#### Scenario: archived micro-fragments compress without becoming current authority

- GIVEN archived planning documents are small chapter fragments of one retained historical packet
- AND their content can be preserved under stable sections in one archive ledger
- WHEN maintainers prune the packet family
- THEN the original micro-fragment files MAY be deleted
- AND the retained ledger MUST remain archival evidence rather than current authority
- AND active docs MUST route current behavior or decisions to OpenSpec, ADR/DEC, guides, operations,
  package docs, or other owning surfaces

#### Scenario: old fragment paths remain redirectable

- GIVEN an archived planning micro-fragment file is deleted after compression
- WHEN historical links or semantic-link normalization resolve the old path
- THEN `docs/_meta/redirects.toml` MUST map the old path to the retained ledger or a narrower ledger
  section
- AND generated registry, catalog, fact ledger, and toctree projections MUST point at existing
  current paths
