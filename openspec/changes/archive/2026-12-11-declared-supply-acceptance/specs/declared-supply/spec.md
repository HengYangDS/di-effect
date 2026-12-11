## REMOVED Requirements

### Requirement: Declared Supply Tracks The Latest Stable Release Outside The Cooldown

**Reason**: The requirement asserted that every resolved dependency, pinned tool and pinned CI
action names the latest stable release published outside the cooldown. Nothing in the repository
enforces that at resolution time and no proof resolves an index, so the claim could neither hold
nor be refused; measured for this Change, a lock refresh moves 23 of 327 packages. The refresh is
owned and run by the owner's weekly supply wave, outside the proof. Its other clause — a
pre-release must not replace a stable release — is kept: it is restored in the first requirement
below, with a test.

**Migration**: The cooldown mechanism replaces it in three requirements below, and the
pre-release rule moves with them. What does not move is the record of a generated action pin that
diverges from its latest eligible release: this repository can prove that its projection is not
hand-edited, not that ETHOS's template is current, so that record belongs to the wave and to ETHOS
(the prior record, `openspec/changes/archive/2026-12-08-supply-chain-refresh/design.md`, names
`jdx/mise-action` behind its latest release). The obligation to hold the supply at the latest
eligible release stays with the weekly supply wave, named in this capability's Purpose.

## ADDED Requirements

### Requirement: The release cooldown is declared once and the uv resolver honours it

The repository SHALL declare one release cooldown; uv's `exclude-newer` and the toolchain's
`minimum_release_age` MUST state the same span. The resolver MUST refuse a release inside it, take
the newest stable release outside it, prefer that stable release over a newer pre-release, and
refuse an exact version inside it. A stricter declaration here MUST win over the default.
Enforcement over a tool's version request is the toolchain's own, declared here and unproven.

#### Scenario: An eligible newer release is taken

- **WHEN** a dependency has two stable releases outside the declared cooldown and the lock is
  resolved
- **THEN** the lock records the newer of the two
- Acceptance: tests/unit/repository/test_declared_supply.py::test_an_eligible_newer_release_is_taken

#### Scenario: A release inside the cooldown waits

- **WHEN** a dependency's newest stable release was published inside the declared cooldown, older
  eligible releases exist, and the lock is resolved
- **THEN** the lock records the newest release outside the cooldown, not the fresh one
- Acceptance: tests/unit/repository/test_declared_supply.py::test_a_release_inside_the_cooldown_waits

#### Scenario: A pre-release does not replace a stable release

- **WHEN** a dependency has an eligible stable release and a pre-release, both outside the cooldown,
  and the lock is resolved
- **THEN** the lock records the stable release; and when the same dependency has no eligible stable
  release, the letter of this clause does not forbid the pre-release
- Acceptance: tests/unit/repository/test_declared_supply.py::test_a_prerelease_does_not_replace_a_stable_release

#### Scenario: An exact version inside the cooldown is refused

- **WHEN** a manifest declares a dependency with an exact version whose release is inside the
  cooldown and the lock is resolved
- **THEN** the resolver refuses the version and names the cooldown as the reason
- Acceptance: tests/unit/repository/test_declared_supply.py::test_an_exact_version_inside_the_cooldown_is_refused

#### Scenario: A longer local cooldown wins

- **WHEN** the repository declares a cooldown longer than the default and a release falls between
  the two
- **THEN** the resolver refuses that release, as the longer declaration requires
- Acceptance: tests/unit/repository/test_declared_supply.py::test_a_longer_local_cooldown_wins

#### Scenario: Both resolvers declare the same cooldown

- **WHEN** the repository's resolver declarations are read together
- **THEN** the uv cooldown and the toolchain cooldown state one span
- Acceptance: tests/unit/repository/test_declared_supply.py::test_both_resolvers_declare_the_same_cooldown

### Requirement: The committed lock was built under the declared cooldown

The lock file SHALL record the span it was resolved under, and every file it holds MUST have been
published outside that span. The moment the span counts back from is the lock's own resolution, and
the repository reads it as the commit that last wrote the lock; a later commit widens the window
and can hide a violation, so this check is weaker than the resolver's rule and never stronger.

#### Scenario: The lock records the span it was resolved under

- **WHEN** the lock file and the repository's cooldown declarations are read together
- **THEN** the span the lock records equals the span the uv declaration states
- Acceptance: tests/unit/repository/test_declared_supply.py::test_the_lock_records_the_declared_cooldown

#### Scenario: No locked file was published inside the lock's cooldown

- **WHEN** the upload time of every file the lock holds is compared with the lock's last commit
  less the recorded span
- **THEN** no file is newer than that moment, and no file the lock holds lacks a stated time
- Acceptance: tests/unit/repository/test_declared_supply.py::test_the_lock_holds_no_file_inside_its_cooldown

### Requirement: A pin is moved by the source that writes it

A tool pin SHALL be the version the toolchain lock resolved. A generated pipeline's action commit
MUST be the one its projection template states, pinned by commit rather than by tag, and every
tracked pipeline file MUST be one the projection wrote; a pin that has to move is moved through
the template's owner.

#### Scenario: A tool pin is the version the toolchain lock resolved

- **WHEN** the toolchain declaration and its lock file are read together
- **THEN** every declared tool names the version the lock records for it
- Acceptance: tests/unit/repository/test_declared_supply.py::test_every_tool_pin_is_the_version_the_lock_resolved

#### Scenario: A generated action pin is the template's, not a hand edit

- **WHEN** the generated workflow's action commits are compared with the projection template that
  compiled it, and the tracked tree is searched for a pipeline file the projection did not write
- **THEN** the workflow's commits are the template's, every one of them is a commit, and every
  tracked pipeline file is a generated one
- Acceptance: tests/unit/repository/test_declared_supply.py::test_the_action_pins_match_the_template_the_projection_compiles_from, tests/unit/repository/test_declared_supply.py::test_every_tracked_pipeline_file_is_generated
