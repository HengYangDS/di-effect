Every command here is light.

## 1. The preamble

- [x] 1.1 In `CHANGELOG.md`, place the sentence ETHOS declares in the preamble, keeping what the
      file already states about itself (design decision 1). Done when the ETHOS 0.2.0-beta.14
      checker `ethos.repository.release.changelog.preamble_errors` reads this file without an error.
- [x] 1.2 Confirm no released entry changed: the diff shows changes above the first entry heading
      only (design decision 2).

## 2. Check

- [x] 2.1 Run the repository's check `mise run check` on the lane's head, under a host ticket when
      it keeps more than two cores busy, and record the result here. Done when it passes.
      (2026-12-08: `mise run check` passed — 3381 tests, four nox sessions, 86.7 s CPU over
      90.9 s wall, 0.95 cores.)
