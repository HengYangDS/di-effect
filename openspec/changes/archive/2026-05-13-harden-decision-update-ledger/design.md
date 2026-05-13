# Design: Harden Decision Update Ledger

## Boundary

The change is scoped to the decision update command runtime and its command binding. Existing
read-only ADR/DEC metadata checks remain the validation authority after a file is written.

## Invariants

- A decision update is a new semantic event, not an edit of the latest historical row.
- The new version must be `major.minor`, greater than the current version, and absent from the
  existing ledger.
- `Decision Change Date` and `Record Review Date` must be explicit dates, and review must not be
  earlier than the change date.
- `Change Class`, `Authority Delta`, and `Evidence` must be explicit so automation cannot emit a
  generic unreviewed changelog row.
- Generated ADR/DEC artifacts still refresh after a successful update unless the caller explicitly
  disables refresh for tests or bounded tooling.

## Rejected Alternatives

- Keep replacing the latest row. Rejected because it destroys the historical change ledger and makes
  version history untrustworthy.
- Allow same-version updates. Rejected because the command is named as a decision update; typo and
  prose-only fixes should remain ordinary document edits followed by metadata checks.
- Keep generic defaults for ledger text. Rejected because default ledger evidence creates plausible
  but unaudited history.
