## MODIFIED Requirements

### Requirement: Markdown Format Gates Use Canonical Formatter Semantics

Repository Markdown format gates MUST evaluate tracked Markdown files using the repository-owned
formatter wrapper and MUST require hosted docs mdformat failures on live OpenSpec spec files to be
closed by `di-effect docs format markdown`.

#### Scenario: pre-push policy reports live proof-baseline spec format drift

- GIVEN pre-push full policy reports the live proof-baseline OpenSpec file as not formatted
- WHEN the drift is repaired
- THEN maintainers MUST run `di-effect docs format markdown` on the reported spec file
- AND the repair MUST NOT use raw `mdformat` or hand-edit Markdown wrapping to bypass repository
  formatter semantics
