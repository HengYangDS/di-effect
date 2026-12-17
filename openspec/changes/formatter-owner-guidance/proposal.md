# Proposal: Correct the Formatter Ownership Guidance in CONTRIBUTING

## Why

`CONTRIBUTING.md` tells readers that `ethos lane format --check <path>` answers
`source_format_other_owner` for a path under an active Change and checks nothing, and gives a
separate manual Prettier command to check a Change's own Markdown. That was beta.14 behaviour.
Under ETHOS 0.2.0-beta.16 the `official-openspec` ownership row holds only
`openspec/changes/*/.openspec.yaml`, so an active Change's Markdown and TOML files are owned by the
repository's Markdown and TOML formatters and checked by `ethos lane format --check`. Only the
Change's `.openspec.yaml` keeps another owner, and a refusal names that owner's check. A reader
following the current text either skips the Change files or reaches for a command that ETHOS now
covers.

## What Changes

- The formatter paragraph says what `ethos lane format --check <path>` checks and what a
  `source_format_other_owner` refusal names; the manual Prettier command is removed.
- The pre-archive check list asks for `ethos lane format --check` on the Change's own Markdown and
  TOML files too, and names the Change's `.openspec.yaml` as the path that keeps another owner.

Out of scope: other documentation statements about ETHOS behaviour, and the archived Changes that
describe the earlier refusal.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The Change corrects contributor guidance; no requirement changes.

## Impact

- `CONTRIBUTING.md`.
