# Design: Enforce layered defaults SSOT

## Context

The repository already had partial cleanup for env files, artifact paths, and policy TOML. The
remaining gap was governance for script-level collaboration defaults: some scripts still embedded
tracked defaults directly in Python, while others had started using layered TOML profiles. That
state increases cognitive load and makes future migrations inconsistent.

## Decision

Use a single layered-defaults contract:

1. CLI explicit values
2. Environment override path
3. Tracked repo override TOML under `.config/tooling/automation/`
4. Packaged baseline TOML under `di_effect_tooling/pkgdata/profiles/`
5. Code invariants and derivation logic only

Code invariants stay in Python when they are not collaboration data. Examples:

- deriving a target provider from the chosen source provider
- normalizing blank strings to `None`
- canonical path resolution helpers

## Enforcement

The new gate validates four things for each registered script:

1. The script imports and calls `load_toml_pkgdata_profile_strict`
2. The script exposes `_PROFILE_ENV`, `_PROFILE_DEFAULT_REL`, and `_PROFILE_PKGDATA_REL`
3. The repo override TOML exists and merges cleanly with the pkgdata baseline
4. Forbidden script-local collaboration constants such as `DEFAULT_*` are absent

## Extensibility

Future migrations should only require:

1. Add one pkgdata baseline TOML
2. Add one tracked repo override TOML
3. Convert the script to the canonical `_PROFILE_*` pattern
4. Register the script in `.config/tooling/repo/layered_defaults.toml`

That keeps the migration surface uniform and discoverable.
