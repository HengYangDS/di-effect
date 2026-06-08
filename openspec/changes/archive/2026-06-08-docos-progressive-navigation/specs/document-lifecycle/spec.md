# document-lifecycle Delta

## ADDED Requirements

### Requirement: Navigation Views Progressively Disclose Authority

Active navigation pages MUST remain derived reader views and MUST route readers from role or task to
the owning authority before exposing broad indexes.

#### Scenario: navigation is not duplicate authority

- GIVEN a portal, zone, or site-index page describes where to read next
- WHEN registry metadata classifies that page
- THEN the page MUST NOT claim canonical authority for the linked subjects
- AND it MUST identify the owner surfaces that carry current truth

#### Scenario: readers can expand from task to deep index

- GIVEN a reader enters through the docs root, Sphinx index, portal, or zone map
- WHEN the reader follows a role or task path
- THEN the path SHOULD name the immediate owner surface first
- AND broad generated or archival indexes SHOULD appear only after the owner path is clear
