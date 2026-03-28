# Delta for proof-baseline

## ADDED Requirements

### Requirement: Proof Lanes Retire Recurring Hygiene Residue

Tracked files touched by proof-baseline hooks MUST be stored in their canonical encoding,
formatting, and docstring state so repeated proof runs do not create avoidable workspace drift.

#### Scenario: archived OpenSpec markdown still carries UTF-8 BOM residue

- GIVEN a tracked archived change Markdown file remains part of repository history
- WHEN the proof-baseline formatting hooks evaluate that file
- THEN the canonical stored form MUST be UTF-8 without BOM
- AND the repository MUST not rely on repeated CI autofixes to remove that residue every run

#### Scenario: helper docstring compliance cleanup preserves behavior

- GIVEN a governed helper module is updated only to satisfy lint, formatter, or docstring policy
- WHEN maintainers refresh that tracked source
- THEN runtime behavior and public API semantics MUST remain unchanged
- AND the proof-baseline lane MUST observe the cleaned source instead of reintroducing the same
  hygiene drift on subsequent runs
