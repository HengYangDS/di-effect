# declared-supply Specification

## Purpose

One declared third-party release cooldown that every resolver honours, a lock built under it, and
pins that only the source writing them moves. The obligation to hold the supply at the latest
stable release outside the cooldown belongs to the repository's weekly supply wave, which refreshes
the lock and the pins under this cooldown; a stricter local declaration wins over the default.

## Requirements

### Requirement: Declared Supply Tracks The Latest Stable Release Outside The Cooldown

Every resolved dependency, every pinned tool and every pinned CI action MUST name the latest stable
release that was published at least 24 hours before the resolution. A pre-release MUST NOT replace a
stable release, and a repository's own declared cooldown or floor wins over this one where it is
stricter.

#### Scenario: An eligible newer release is taken

- **WHEN** a dependency has a newer stable release published more than 24 hours ago, and the lock is
  resolved
- **THEN** that release is the version the lock records

#### Scenario: A release inside the cooldown waits

- **WHEN** a dependency's newest stable release was published less than 24 hours ago, and the lock
  is resolved
- **THEN** the previously resolved stable release stays in the lock

#### Scenario: A pinned tool names an eligible release

- **WHEN** a tool pin names a release older than the newest stable release that is outside the
  cooldown
- **THEN** the pin names that newest eligible release

#### Scenario: An exact version in a manifest is a pin

- **WHEN** a dependency manifest declares a dependency with an exact version, which resolving the
  lock never moves
- **THEN** that version names the newest stable release outside the cooldown, as a tool pin does

#### Scenario: A CI action is pinned to its latest release's commit

- **WHEN** a workflow pins an action by commit
- **THEN** that commit is the one the action's latest release tag names

#### Scenario: A stricter local declaration wins

- **WHEN** a repository declares a longer cooldown or a higher floor than this requirement implies
- **THEN** the local declaration is the one the supply follows

#### Scenario: A generated action pin belongs to the projection's owner

- **WHEN** a pinned CI action's commit is compiled from a generated projection that the repository
  does not author
- **THEN** the divergence from that action's latest eligible release MUST be recorded with the
  projection's owner
- **AND** the generated projection MUST NOT be hand-edited to move the pin
