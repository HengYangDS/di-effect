## ADDED Requirements

### Requirement: Markdown Format Gates Use Canonical Formatter Semantics

Repository Markdown format gates MUST evaluate tracked Markdown files using the repository-owned
formatter wrapper and MUST require hosted docs mdformat failures on live OpenSpec spec files to be
closed by `di-effect docs format markdown`.

#### Scenario: hosted docs mdformat failure names live OpenSpec specs

- GIVEN a hosted docs or policy job reports live OpenSpec spec files as not formatted
- WHEN the drift is repaired
- THEN maintainers MUST run `di-effect docs format markdown` on the reported spec files
- AND the repair MUST NOT use raw `mdformat` or hand-edit Markdown spacing to bypass repository
  formatter semantics
