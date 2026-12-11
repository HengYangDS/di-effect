# Design: Bind Declared Supply To The Cooldown The Resolvers Honour

## Context

`declared-supply` was created on 2026-12-11 by moving one requirement out of `package-isolation`
unchanged. That requirement asserts that every resolved dependency, every pinned tool and every
pinned CI action names the latest stable release published at least 24 hours earlier. Three of its
seven scenarios assert the tree is at that state now, and the tree is not: a `uv lock --upgrade`
dry run resolves 23 of 327 packages to newer releases. The proof resolves no index, so it cannot
judge any of the three.

What the repository does hold is the cooldown. `pyproject.toml` sets `exclude-newer = "24 hours"`
under `[tool.uv]`, and uv records the span in `uv.lock` as `exclude-newer-span = "PT24H"`.
`.config/mise/config.toml` sets `minimum_release_age = "24h"`, and mise's own documentation states
that the cutoff applies when it resolves a version request such as `latest` or `22`, never to an
exact version and never to a version recorded in `mise.lock`. `.config/mise/mise.lock` records every
tool the repository installs.

Measured for this Change, on uv 0.13.13: a local index that states each file's `upload-time`
bounds resolution exactly as an index would. With `exclude-newer = 24 hours`, a release uploaded
11 hours ago is refused and a release uploaded 10 days ago is taken; with `48 hours` the same tree
takes a release uploaded 46 hours ago and refuses a 36-hour one; an exact `==` pin on the 11-hour
release is refused with a message naming the cutoff. Stripping `upload-time` leaves uv unable to
place the releases at all, which is why the tests build files with explicit ages rather than
reading the wall clock.

## Goals / Non-Goals

Goals: state the cooldown as the mechanism the repository can prove; bind every scenario to a test
that fails when the mechanism is broken; keep the "at the latest release" obligation where it is
owned and executed, the weekly supply wave.

Non-goals: refreshing the lock, moving a pin, judging whether the tree is current, and editing
ETHOS's pipeline template.

## Decisions

### D1 — The Purpose is corrected by this Change, because OpenSpec's archive cannot correct it

A delta's `## Purpose` reaches a new main spec and is ignored for an existing capability. Measured
here: a delta carrying `## Purpose` and `## MODIFIED Requirements` archives with the old Purpose
intact, and one carrying `## Purpose` with `## REMOVED` and `## ADDED` sections does the same. A
capability's Purpose is therefore a document no Change can move through the delta path.

The current Purpose asserts the "latest release" rule the requirement stops asserting, so leaving
it would publish a false sentence as accepted intent. This Change states the corrected Purpose in
its own commit, next to the delta that changes the rule, and `design.md` records why. The
alternative — creating a second capability with a correct Purpose and emptying this one — trades one
document for two and leaves the false one behind; it is refused.

### D2 — "At the latest release" leaves the spec; the weekly wave owns it

The objective is real and is being carried out: the owner's standing instruction of 2026-12-08 is
that every ETHOS-governed repository's supply moves to the latest stable release at least 24 hours
old, on a weekly cadence, and the wave that performs it is the owner's scheduled task
`fleet-supply-weekly-wave`, whose own brief of 2026-12-08 names every ETHOS-governed repository.
That brief is where the schedule is read; this design records the owner, not the schedule. A spec rule is a promise the proof refuses when broken; this one cannot be refused by a
proof that resolves no index, so it would be a rule with no enforcer — the same defect the
`telemetry` binding found in a clause that could not fail.

The spec therefore states what the repository enforces at resolution time and names the wave as the
owner of the refresh in its Purpose. The trade-off is real: nothing in the proof notices a lock
that ages for a month. What notices it is the wave's audit, and the lock's own cooldown still
refuses a release that was published too recently when the next refresh does run.

### D3 — Each clause is bound to the resolver it describes, not to a reading of the files

Three of the current scenarios describe what a resolver does. A test that read
`exclude-newer` and asserted it says `24 hours` would pass on a uv that ignored the setting,
so the resolution scenarios run uv itself: a per-module fixture builds a local index whose entries
state the package's name, the file's SHA-256 and its `upload-time`, and each test resolves a
scratch project offline against it. The cases are the three releases the fixture creates — one
hour old, 36 hours old and ten days old — so the 24-hour and 48-hour outcomes differ and a fixture
that lost an entry fails rather than passes.

The lock's own scenarios are file readings, because the lock is what the resolver wrote: the span
it records, the tool versions it records, and the upload times of the files it holds.

The two resolvers are not equal in what this proves. The behaviour clauses — refuse, take, prefer
a stable release, refuse an exact version — are bound to uv, which the fixture drives. The
toolchain manager's own enforcement of the span over a version request is mise's behaviour over
GitHub-backend tools, and the repository's pins are exact versions, which mise does not filter at
all; so for that resolver the requirement holds the declaration to one span and the lock to the
version it resolved, and claims nothing more. The requirement says so in its own last sentence.

### D4 — The lock's age is measured against the commit that last wrote the lock

"No locked file was published inside the lock's own cooldown" needs two facts: the span, which the
lock records, and a moment the lock was produced. The moment comes from
`git log -1 --format=%cI -- uv.lock`. A commit that touches the lock without re-resolving moves
that moment later, and a later moment only widens the window, so the test can pass where the
resolver did fail — it is weaker than uv's own rule, never wrong about what it does prove. The
alternative moments are all worse: the file's modification time is the checkout's time on a fresh
clone, and the newest upload time in the lock is circular.

`git` is required, and so is a moment: an empty `git log` answer fails with a message naming it,
rather than a bare parse error. A test that skipped when git was absent would pass a gate that
proves nothing when every test skips, which is the failure `repository-checks` was taught to
refuse. The requirement states the same weakness in its own words, so the accepted intent carries
it rather than hiding it in a design note.

### D5 — The generated pipeline is held to its template, and the pin is moved there

The third scenario about "the latest release" becomes the obligation this repository can keep: the
action commits in `.github/workflows/ci.yml` are the ones ETHOS's projection template states, and
no other tracked file uses an action. The test reads the template from the installed ETHOS product
through `mise where`, the same toolchain the proof runs, and takes the template's path inside the
product from the projection policy's own `common` entry rather than restating it; three failures
that would otherwise look alike — the product not installed, no template under it, more than one
resource tree — are asserted apart so the message says which happened. An upgrade that moves a pin
before the projection is refreshed stays a divergence and is the intended signal.

This overlaps the proof's `source-integrity` gate on purpose. The gate compares both generated
files with the compiled projection; the test states the repository's own version of the rule, so a
pin hand-edited in a lane fails `mise run check` before a proof is spent. The `repository-checks`
capability already holds that a local check must not silence what a gate enforces; this is the same
rule from the other side.

When ETHOS moves a template action commit, the test fails and the projection is updated through
`ethos lane project`, which is the owner's route. That failure is the intended signal, not a flake.

The scan for another file using an action reads `uses:` lines only, so prose that quotes a pin, a
`git+https://…@<commit>` requirement and an archived Change that records a pin are not mistaken
for one, and a second workflow that used an action by tag is caught.

### D6 — The pre-release rule is kept, because it is the one clause the repository can prove

The removed requirement also held that a pre-release must not replace a stable release. Dropping
it along with the "latest release" clauses would have been a silent widening: uv's default
(`if-necessary-or-explicit`) happens to prefer the stable release, and the repository deliberately
refuses a pre-release of `dbt-core`, so the accepted intent would have stopped commanding what the
repository does.

The clause is kept and bound by a test that resolves the same dependency twice: with an eligible
stable release and a newer eligible pre-release, the lock records the stable one; with no eligible
stable release, the pre-release is taken. The second half is what keeps the first from passing for
the wrong reason — it shows the preference is a preference, not an exclusion that would make the
first assertion true whatever the spec said.

## Risks / Trade-offs

- **A lock can age without the proof noticing.** D2 names the wave as the owner. The cooldown still
  bounds what a refresh may take; nothing bounds how long a refresh is deferred.
- **The resolver test depends on uv's index contract.** If uv stops reading `upload-time` from a
  file index, the fixture resolves nothing and four tests fail loudly. That is the correct failure:
  it means the cooldown's enforcement changed.
- **The template test depends on the installed product.** A machine without the ETHOS toolchain
  fails it. The proof always has the toolchain: `toolchain-setup` installs it, and
  `test_interpreter_matrix.py` already requires `mise` on `PATH`.
- **A hand-written Purpose is a first for this repository.** Every edit to `openspec/specs/` so far
  came from an archive commit. D1 records the product limit that forces it, and the archive step
  preserves the corrected text.

## Migration Plan

None: no lock, dependency, code path or consumer changes. The spec's rule narrows to what the
repository enforces, and the wide form keeps its owner.
