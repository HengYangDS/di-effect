# Document Lifecycle Specification Delta

______________________________________________________________________

## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface.

#### Scenario: governed docs refresh canonical SSOT references without changing authored meaning

- GIVEN a governed document references one canonical repo control surface, generated view, or SSOT
  entrypoint
- WHEN maintainers run the tracked hygiene refresh for that document
- THEN the stored form MAY replace raw path prose with a stable tracked link to the same canonical
  surface
- AND authored meaning outside that structural reference normalization MUST remain unchanged
