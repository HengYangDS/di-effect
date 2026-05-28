# Design

## Decision

Archive detection stays local to the reference-label validator: if a selected Markdown path contains
an `archive` segment, the checker skips it before reading file contents.

## Reuse

- Reuse the existing reference-label scanner and cache behavior.
- Reuse `Path.parts` instead of adding a new archive registry or baseline.

## Tradeoffs

This means explicit scans of archived records do not enforce the new label convention. That is
intentional: archived documents preserve historical wording, while live surfaces and active changes
still fail on generic `source` link labels.
