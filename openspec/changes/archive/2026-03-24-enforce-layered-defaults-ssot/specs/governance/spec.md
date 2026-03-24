# Delta for Governance

---

## ADDED Requirements

### Requirement: Layered Collaboration Defaults

Human-authored collaboration defaults MUST resolve through the canonical layered order:
CLI explicit values, env override path, tracked repo override TOML, packaged pkgdata baseline,
and code invariants last.

#### Scenario: Repo override extends packaged baseline

- GIVEN a governed automation script with a pkgdata baseline profile
- WHEN the repository provides a tracked override TOML for that script
- THEN the override MUST merge on top of the baseline without introducing unknown keys
- AND contributors can audit the tracked collaboration defaults in one predictable repo location

#### Scenario: Local machine values stay outside git

- GIVEN a contributor needs local usernames, tokens, or machine-specific paths
- WHEN they customize runtime settings
- THEN those values MUST live in untracked local overlays such as `.local` or `.env.*.local`
- AND the tracked repo/profile contract remains machine-neutral

### Requirement: Layered Defaults Governance Gate

Every script registered for layered defaults MUST declare the canonical profile constants and load
them via the shared strict loader.

#### Scenario: Migrated script drifts back to inline defaults

- GIVEN a governed script registered in the layered defaults policy
- WHEN the script reintroduces `DEFAULT_*` collaboration constants or stops using the shared loader
- THEN the layered-defaults gate MUST fail
- AND the violation MUST identify the script and the broken contract
