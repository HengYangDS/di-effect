# Proposal

## Why

The owner's instruction of 2026-12-08 moves every ETHOS-managed repository's supply to the latest
stable release, holding each new release for 24 hours first, with a repository's own stricter
declaration winning. di-effect's lock trails by 56 packages, Mise is one release behind, and one
CI action is behind Mise-action's latest release.

Nothing here needs the older versions. The repository supports Python 3.12 to 3.14, declares its
requirements as floors rather than pins, and carries no version branch to delete: a search for
`sys.version_info`, `pydantic.v1`, `typing_extensions` and compatibility shims across every package
found none. The code is already written for the current interfaces, so the supply is what lags.

## What Changes

- `uv.lock`: every package to its latest stable release that is at least 24 hours old at resolution
  time. The root already declares `exclude-newer = "24 hours"`, so the rule is enforced by the
  resolver rather than remembered.
- Tools: `uv` 0.13.10 → 0.13.13. The Mise release floor 2026.11.14 → 2026.12.4, in
  `.config/mise/config.toml` and in the CI verification pin, and `.config/mise/mise.lock`
  regenerated. Mise 2026.12.5 is published but inside the cooldown, so it waits for a later change.
- CI: `actions/checkout` at v7.0.1 and `actions/upload-artifact` at v7.0.2 each name the commit of
  their latest release. `jdx/mise-action` does not: the generated workflow pins v5.2.7's commit,
  which the installed ETHOS template owns, while v5.5.0 is eligible and v5.6.0 is inside the
  cooldown. The repository cannot write that pin, so this change reports the divergence and records
  its owner instead of moving it.
- `package-isolation` gains one requirement: the declared supply tracks the latest stable release
  outside the cooldown.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: adds one requirement that the declared supply tracks the latest stable
  release outside the repository's cooldown. The existing requirements keep their text.

## Impact

- No public API changes and no behaviour the suite can observe, unless a library's new release
  changed behaviour — which the checks and the full proof decide, not this document.
- The one version fact this repository owns transitively is a library's release, not a package's
  contract; the workspace floors stay as they are.
- `openspec/changes/ducklake-research-dataset` is parked on another lane and also moves `uv.lock`.
  Whichever lands second rebases; this change does not touch that lane's files.
