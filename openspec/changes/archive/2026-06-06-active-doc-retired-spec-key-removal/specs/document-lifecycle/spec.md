## MODIFIED Requirements

### Requirement: Active Docs Reference Live OpenSpec Capability Specs

Active governed docs MUST reference OpenSpec authority through live capability-local
`openspec/specs/<capability>/spec.md` surfaces in metadata and prose, and metadata references MUST
use canonical `links` list entries or `links.specs` collections rather than retired singular
`links.spec` keys.

#### Scenario: active docs reject retired singular OpenSpec metadata keys

- GIVEN an active governed document declares `links.spec` in frontmatter
- WHEN `di-effect docs check governance active-doc-links` scans the document
- THEN the check MUST fail with the concrete path and line
- AND maintainers MUST express the OpenSpec reference as a `links` list entry or `links.specs`
  collection item
