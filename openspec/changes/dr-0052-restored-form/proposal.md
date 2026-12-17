# Proposal: Bring the Restored DR-0052 to the beta.16 Record Form

## Why

The beta.16 bind restored DR-0052 as a superseded file. An independent review of that Change found
the file copied as it last was: its front matter keeps the old keys `owner` and
`record_reviewed`, puts `relations` before `decision_id`, names `dr-0052` as its subject and has no
`restored_from`, where the contract a record that comes back must follow asks for the contract keys
in order, `restored_from`, and the banner. The same review found three smaller inaccuracies: the
index row shortens the record's title, DR-0054 does not list the package index that DR-0052
rejected and that stays rejected, and the CHANGELOG line calls the record kept and leaves the
previous day's date.

## What Changes

- DR-0052's front matter follows the contract's keys and order, with the file's topic as `subject`,
  `restored_from` naming the commit and path it returns from, and no `owner` or `record_reviewed`.
- DR-0054's rejected alternatives list the package index.
- The index row links DR-0052 by its full title.
- `CHANGELOG.md` says DR-0052 is restored and is dated 2026-12-17.

Out of scope: the other decision records written under earlier releases, whose front matter still
uses the old keys, and DR-0054's own front matter keys.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The Change repairs records and the changelog; no requirement changes.

## Impact

- `docs/decisions/`, `CHANGELOG.md`.
