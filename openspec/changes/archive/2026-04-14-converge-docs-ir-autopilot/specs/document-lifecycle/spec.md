# Spec Delta: Document Lifecycle

## Capability: `document-lifecycle`

---

## ADDED Requirements

### Requirement: Package-Owned Documentation Truth Sources

Documentation truth sources MAY live in `packages/*/docs/` directories. The DocOS registry MUST resolve package-owned documentation paths relative to the repository root.

#### Scenario: Package-Owned Doc Resolution

- GIVEN a document at `packages/di-effect-core/docs/README.md`
- WHEN the DocOS catalog is generated
- THEN the entry MUST be present with the correct relative path
- AND its exist status MUST be true
