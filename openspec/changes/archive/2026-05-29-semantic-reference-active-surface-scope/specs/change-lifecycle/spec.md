## MODIFIED Requirements

### Requirement: Archive Live Spec Scope Guard

The repository archive closeout path MUST reject live OpenSpec spec edits that do not have a
matching changed delta spec for the same capability, except when the live spec change is limited to
Markdown link destination metadata, reference-definition metadata, or wrapping that leaves rendered
requirement prose unchanged.

#### Scenario: archive guard accepts rendered-prose-equivalent link metadata cleanup

- GIVEN a checkout changes `openspec/specs/<capability>/spec.md`
- AND the change only renames Markdown reference keys, updates link destination metadata, updates
  reference-definition rows, or rewraps prose without changing visible requirement text
- AND no changed delta spec exists at `openspec/changes/**/specs/<capability>/spec.md`
- WHEN `di-effect repo openspec check live-spec-diff` runs
- THEN the command MUST accept the live spec change as document-lifecycle hygiene
- AND visible requirement, scenario, or acceptance text changes MUST still require a matching
  capability delta
