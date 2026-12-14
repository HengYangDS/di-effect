# Proposal

## Why

`CONTRIBUTING.md` tells a reader to check a Change's own Markdown with `ethos lane format --check`. That
command refuses those paths: under `openspec/changes/<name>/` it reports `source_format_other_owner` and
checks nothing, while the same command passes for `CONTRIBUTING.md`, for a tracked TOML file and for a
test module. A reader who follows the sentence is blocked and learns nothing about the file.

## What Changes

- `CONTRIBUTING.md` states that `ethos lane format` does not cover a Change's own files, and names the
  repository's Prettier configuration as the check for them.
- The pre-archive step names that check instead of the one that refuses.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This states how an existing formatter is reached; no requirement states it, and no check reads
this file's prose.

## Impact

- Affected: `CONTRIBUTING.md`, two places.
- Not affected: any check, gate or formatter setting. This records what those already do.
