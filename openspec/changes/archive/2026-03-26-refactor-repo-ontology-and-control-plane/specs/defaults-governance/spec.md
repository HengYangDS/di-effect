# Delta for defaults-governance

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Layered Collaboration Defaults

Human-authored collaboration defaults MUST resolve through the canonical action-profile order:
CLI explicit values, env override path, tracked repo action profile contract TOML, packaged pkgdata
baseline, and code invariants last.

#### Scenario: Repo action profile extends packaged baseline

- GIVEN a governed automation script with a pkgdata baseline profile
- WHEN the repository provides a tracked action profile contract TOML for that script
- THEN the contract MUST merge on top of the baseline without introducing unknown keys
- AND contributors can audit the tracked collaboration defaults in one predictable repo contract
  surface

#### Scenario: Local machine values stay outside git

- GIVEN a contributor needs local usernames, tokens, or machine-specific paths
- WHEN they customize runtime settings
- THEN those values MUST live in untracked local overlays such as `.local` or `.env.*.local`
- AND the tracked repo action profile contract remains machine-neutral

### Requirement: Layered Defaults Governance Gate

Every script registered in action profile contracts MUST declare the canonical profile constants and
load them via the shared strict loader.

#### Scenario: Migrated script drifts back to inline defaults

- GIVEN a governed script registered in the action profile contracts policy
- WHEN the script reintroduces `DEFAULT_*` collaboration constants or stops using the shared loader
- THEN the action-profile-contracts gate MUST fail
- AND the violation MUST identify the script and the broken contract

______________________________________________________________________

## RENAMED Requirements

### Requirement: Layered Collaboration Defaults

- FROM: Layered Collaboration Defaults
- TO: Tracked Collaboration Defaults

### Requirement: Layered Defaults Governance Gate

- FROM: Layered Defaults Governance Gate
- TO: Action Profile Contract Governance Gate
