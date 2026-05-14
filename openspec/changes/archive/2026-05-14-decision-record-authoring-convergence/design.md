# Decision Record Authoring Convergence Design

## Context

ADR and DEC are two authority families over one decision-record mechanism. The previous automation
covered semantic updates and generated index refresh, but it did not own the full lifecycle. That
left the highest-risk lifecycle transitions, especially supersession and archive movement, as manual
edits across multiple files.

## Decisions

- Introduce a public `di_effect_tooling.docs.decisions.records.codec` module as the shared semantic
  record layer for locating, parsing, rendering, and mutating primary ADR/DEC records.
- Keep mutating workflows in `di_effect_tooling.docs.decisions.lifecycle.authoring`, behind
  `di-effect docs decision create|supersede|archive|check`, so quality checks remain read-only
  unless explicitly documented as derived-artifact refreshers.
- Add `decision-boundary` as a conservative classifier gate. It rejects obvious family drift without
  trying to replace human judgment about nuanced authority boundaries.
- Replace the previous `version-history` selection-only scan with a semantic table parser for
  explicit `## Version History` sections.
- Extend `decision-family-symmetry` to validate README/template command coverage so ADR and DEC
  cannot drift back into asymmetric operating instructions.

## Risks And Mitigations

- Supersession touches two records and moves one file. The command requires `--from-version`,
  validates ledger evidence, writes the old record to archive, removes the accepted copy, and
  refreshes derived artifacts only after successful validation.
- Boundary classification can create false positives if it is too broad. The first gate is
  intentionally conservative and focuses on scope vocabulary plus DEC-only rejection of ADR
  metadata.
- Version History tables outside decision records vary in the third column name. The gate only
  requires `Version` and `Date` as the first two columns, then validates uniqueness and ordering.
