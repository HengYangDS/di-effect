# Proposal: Move The Pins The Repository Owns To The Latest Stable Releases

## Why

The tool pins have not moved since the refresh that last set them, and the repository's own
cooldown now admits newer stable releases: Python 3.14 has 3.14.11, `uv` has 0.13.15, and Mise has
2026.12.7. A pin that lags an admitted release is the state the weekly supply wave exists to
correct, and this is that wave's turn.

## What Changes

- `.config/mise/config.toml` pins Python 3.14.11, `uv` 0.13.15 and raises the Mise floor to
  2026.12.7. `github:gitleaks/gitleaks` stays at 8.30.1, which is already the latest stable
  release, and `github:HengYangDS/ethos` stays at its pre-release.
- `.config/ci/verification.toml` sets `supply.mise_version` to 2026.12.7, the release the toolchain
  floor names, so both Forges install the Mise the repository declares.
- `.config/mise/mise.lock` is regenerated from the new pins.
- Both generated Forge files are regenerated from the projection, which is their only owner.
- `uv.lock` is relocked with `uv lock --upgrade`, so every resolved package is the newest release
  the declared cooldown admits.

Out of scope: the ETHOS runtime pin, a pre-release that the governance tool owns and that moves
through its own Change; the action commits inside the installed projection template, which belong
to ETHOS and are recorded with that owner rather than edited here; raising a declared floor; and
the cooldown policy itself.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. No requirement changes: the refresh moves pins and resolutions, and every rule that governs
them is stated already.

## Impact

- `.config/mise/config.toml`, `.config/mise/mise.lock`, `.config/ci/verification.toml`,
  `uv.lock`, `.github/workflows/ci.yml` and `.gitlab-ci.yml`.
- No package source, no public API, no declared dependency floor.
