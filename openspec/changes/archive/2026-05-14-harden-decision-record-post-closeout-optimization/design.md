# Design

## Decision

Extend the existing decision-record automation rather than adding a new governance command. The
existing `adr-metadata`, `dec-metadata`, `decision-artifacts`, and `decision-family-symmetry` gates
already own the right boundaries, so this change tightens those checks and generated views.

## Design Points

- Body metadata order is checked by metadata validation because it is a primary-record shape
  invariant, not only a template convention.
- The normalizer remains in `docs.decisions.metadata.order` so create, update, tests, and checks use
  one canonical order table.
- Decision graph lenses are generated from the existing edge inventory. They do not add authority;
  they group existing derived edges for review.
- Authoring precheck output stays in the existing terminal success/detail and dry-run report
  channels. It does not introduce a second log format.
- Audit/closeout contradiction detection belongs in family symmetry because it checks the family
  mechanism around ADR and DEC, not record content.

## Risks

- Normalizing all primary records creates a broad documentation diff. The change is mechanical: only
  body metadata line order changes, while decision versions, decision dates, and ledger rows remain
  unchanged.
- Extra CLI detail can break brittle output tests. Unit tests are updated to pin the new concise
  precheck summaries.
