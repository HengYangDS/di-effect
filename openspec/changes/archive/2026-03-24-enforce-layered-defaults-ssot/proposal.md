# Proposal: Enforce layered defaults SSOT

---

## Intent

Turn the ongoing env/path/default cleanup into a reusable repository contract instead of
script-by-script convention. The target is one clear layering rule for collaboration defaults:
pkgdata baseline, tracked repo override, optional local/env override, and code-only invariants.

---

## Scope

In scope:

- Add a machine-readable policy registry for scripts that must use layered TOML defaults.
- Add a CI gate that validates the canonical loader contract and forbids script-local
  collaboration defaults for migrated targets.

- Migrate `run_problem_triggered_acceptance.py` to the same layered profile model already used by
  `run_daily_snapshots.py`.

- Persist the rule in OpenSpec so later migrations reuse one design.

Out of scope:

- Migrating every remaining `_DEFAULTS = SimpleNamespace(...)` script in one change.
- Moving code invariants or derived logic blindly into TOML.
- Introducing tracked local usernames, secrets, or machine-specific paths.

---

## Approach

Use one registry under `.config/tooling/repo/layered_defaults.toml` to declare each governed
script, its repo override TOML, its pkgdata baseline TOML, and its env override key. CI validates
that the script exposes `_PROFILE_ENV`, `_PROFILE_DEFAULT_REL`, `_PROFILE_PKGDATA_REL`, and loads
them through `load_toml_pkgdata_profile_strict`. Repo overrides stay tracked and minimal; local
machine edits remain untracked.

---

## Affected Specs

- [OpenSpec governance-oriented spec group](../../../specs/README.md#governance-oriented)
