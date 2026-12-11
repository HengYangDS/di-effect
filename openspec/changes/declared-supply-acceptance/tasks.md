# Tasks

## 1. The requirement and its scenarios

- [x] 1.1 Replace the capability's requirement with three that state the cooldown mechanism, and
      replace its seven scenarios with ten a test can refuse, the pre-release rule among them. Done when `openspec validate
      declared-supply-acceptance --strict` passes and every scenario carries an `- Acceptance:`
      line naming a test in `tests/unit/repository/test_declared_supply.py`.
- [x] 1.2 Correct the capability's `## Purpose` in the main spec in this Change's commit, and
      record in `design.md` that OpenSpec's archive cannot carry it there. Done when the main
      spec's Purpose states the cooldown and the wave, and no sentence of it asserts a state the
      requirement no longer holds.

## 2. The tests that falsify each clause

- [x] 2.1 Bind the resolution clauses to uv itself: a fixture builds local indexes of stable and
      pre-release files, each one hour, 36 hours, five days or ten days old, and each case resolves
      a scratch project offline against them. Done when the 24-hour cooldown takes the newest
      eligible stable release and refuses the fresh one, the 48-hour cooldown refuses the 36-hour
      one, a newer eligible stable release wins over an older one, an exact pin inside the cooldown
      is refused, an eligible stable release beats a newer eligible pre-release, and a pre-release
      is taken when no eligible stable release exists.
- [x] 2.2 Bind the lock's clauses to the lock: the span it records equals what the uv declaration
      states, and no file it holds was published inside its own cooldown, measured from the commit
      that last wrote it, with no held file lacking a stated time. Done when editing the
      declaration, the recorded span or one upload time fails.
- [x] 2.3 Bind the pin clauses to their owners: every tool pin equals the version the toolchain
      lock resolved, the generated workflow's action commits are the template's, every one is a
      commit rather than a tag, and no other tracked file uses an action. Done when moving one pin,
      one action commit, or adding a `uses:` line to another file fails.
- [x] 2.4 Add `declared-supply` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.
      Done when the two binding tests pass for it.

## 3. Verification

- [x] 3.1 Break each test's subject and confirm its test fails, then restore: one declaration of
      the cooldown, the lock's recorded span, one tool pin, one action commit, a `uses:` line in
      another file, a locked file's upload time moved inside it, an exact pin moved outside the
      cooldown, the oldest release moved inside the longer cooldown, the eligible stable release
      removed, and the mid release made fresh. Done when each failure names the expected test and
      the tree is restored; a mutation that moves two tests is recorded with its reason.
- [x] 3.2 Run `mise run fix`, the `lint`, `imports`, `deps`, `types` and `tests-3.14` sessions, the
      `openspec` strict validation and `mise exec -- ethos prove --host --execute --gate
      source-integrity`. Done when each reports no finding.
