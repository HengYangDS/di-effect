# Proposal: Bind Declared Supply To The Cooldown The Resolvers Honour

## Why

`declared-supply` states one requirement and seven scenarios, and no scenario names a test. The
requirement asserts that every resolved dependency, pinned tool and pinned CI action names the
latest stable release published outside the declared cooldown. Three of its scenarios assert the
tree is at that state at the moment the proof runs, and the tree is not: a lock refresh resolved
today moves 23 of the 327 locked packages, so "names the latest" is false for 23 of them, and no
proof can falsify a claim about upstream releases because the proof resolves no index.

The repository already declares the part it can hold. `pyproject.toml` sets uv's
`exclude-newer = "24 hours"` and records the span in the lock; `.config/mise/config.toml` sets
`minimum_release_age = "24h"` for tool versions. Neither declaration is checked against the other,
nothing proves a resolver honours the cooldown, and nothing proves the committed lock was built
under it. The three scenarios about being current cannot be proved here; the mechanism behind them
can, offline, with the resolver the repository actually uses.

## What Changes

- The requirement is restated as the mechanism: one declared cooldown, declared alike by both
  resolvers and read by uv, with a lock built under it. "Being at the latest release" is removed from
  the spec and left to the weekly supply wave that owns it, which runs outside the proof.
- Ten scenarios replace the current seven, each falsifiable by the repository's own resolver:
  - an eligible newer release is taken, and a release inside the cooldown waits, both resolved by
    uv against a local index that states each upload time;
  - a pre-release does not replace an eligible stable release — the removed requirement's own
    clause, kept and now tested;
  - an exact version inside the cooldown is refused by the resolver rather than installed;
  - a longer local declaration wins over the default;
  - the two resolvers declare the same span, and the lock records the span it was resolved under;
  - no file the lock holds was published inside the lock's own cooldown;
  - every tool pin is the version the toolchain lock resolved;
  - the generated GitHub workflow's action pins are the ones the projection's template states, and
    no other file declares an action commit, so a pin is moved through the projection's owner and
    never by hand.
- `tests/unit/repository/test_declared_supply.py` holds the tests; `declared-supply` joins `BOUND`
  in `tests/unit/repository/test_spec_acceptance.py`.
- The capability's `## Purpose` is corrected in the same commit. It states the same "latest
  release" rule the requirement no longer asserts, and OpenSpec's archive carries a delta's
  `## Purpose` into a new capability only, never over an existing one, so the Change states the
  correction itself (design D1).

Out of scope: refreshing the lock, moving any pin, judging whether the tree is at the latest
release, and the ETHOS template's own action commits. The refresh belongs to the weekly supply
wave; the template belongs to ETHOS.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `declared-supply`: the requirement is replaced by three that state the cooldown mechanism; its
  seven scenarios are replaced by ten that a test can refuse.

## Impact

- Tests: one new module under `tests/unit/repository/`, one line in `test_spec_acceptance.py`.
- Documents: the capability's spec, through this Change's delta and its corrected Purpose.
- No product code, no dependency, no lock change, and no pipeline change.
