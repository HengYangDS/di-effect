# Defaults Governance Specification

______________________________________________________________________

## Purpose

Tracked defaults source-of-truth order and override policy for repository tooling.

______________________________________________________________________

## Requirements

### Requirement: Tracked Collaboration Defaults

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

### Requirement: Action Profile Contract Governance Gate

Every script registered in action profile contracts MUST declare the canonical profile constants and
load them via the shared strict loader.

#### Scenario: Migrated script drifts back to inline defaults

- GIVEN a governed script registered in the action profile contracts policy
- WHEN the script reintroduces `DEFAULT_*` collaboration constants or stops using the shared loader
- THEN the action-profile-contracts gate MUST fail
- AND the violation MUST identify the script and the broken contract

### Requirement: Tracked Tool Defaults Resolve Through SSOT Env Sources

Tracked defaults for repository tool entrypoints MUST resolve through the canonical SSOT-backed env or default sources instead of duplicated inline literals.

#### Scenario: Tool entrypoint needs a tracked default

- GIVEN a script or tool entrypoint that requires a tracked collaboration default
- WHEN it resolves that value at runtime
- THEN it MUST load the value through the repository's SSOT-backed env or default helpers
- AND duplicated inline tracked literals MUST not be the source of truth

### Requirement: Linked Task Worktrees Reuse Primary Tools Env Local Overlay

Repo env helpers MUST reuse the primary worktree `.config/env/tools/.env.tools.local` overlay for a
linked task worktree when that task worktree does not define its own local tools env file.

#### Scenario: task worktree falls back to primary tools local before tracked example

- GIVEN an operator runs a repo tool entrypoint from a linked `task/*` worktree
- AND that task worktree does not contain `.config/env/tools/.env.tools.local`
- AND the primary worktree for the same repository contains that local tools env file
- WHEN repo env helpers resolve the canonical tools env path or repo env defaults
- THEN they MUST reuse the primary worktree local tools env before falling back to
  `.config/env/tools/.env.tools.example`
- AND tracked example values MUST still remain available as fallback defaults for keys missing from
  the primary local overlay

#### Scenario: task worktree local overlay remains authoritative

- GIVEN a linked `task/*` worktree defines its own `.config/env/tools/.env.tools.local`
- WHEN repo env helpers resolve the canonical tools env path or repo env defaults
- THEN the current task worktree local overlay MUST remain authoritative
- AND the primary worktree local overlay MUST NOT override it
