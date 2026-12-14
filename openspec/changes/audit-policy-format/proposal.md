# Proposal: End the Audit Policy File with One Newline

## Why

The commit that removed the four `orjson` records left `.config/checks/pip-audit/policy.toml`
ending with a blank line. Two gates of the full proof refuse it: `config-quality` reports
`more than one trailing newline`, and `source-format` reports `source_format_drift` on the file.
`behavior` and `ducklake-acceptance` then block behind both.

The change that made the edit is archived, and an archived Change covers only the paths it
attested, so this file needs a Change of its own to be written again.

## What Changes

- `.config/checks/pip-audit/policy.toml` is rewritten by the repository's TOML formatter, `taplo`
  under `.config/checks/taplo/taplo.toml`, so it ends with exactly one newline.
- Nothing else changes: the policy's records, its header and the audit session stay as they are.

Out of scope: any record, any judge, and a format pass over any other file.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. Both gates already require the file's formatter output; the file was outside that
requirement, not the requirement itself.

## Impact

- `.config/checks/pip-audit/policy.toml`, whitespace only: one blank line removed at the end.
- No product code, no dependency, no lock and no audit record change.
