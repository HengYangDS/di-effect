# Design: State Why the Noxfile Owes No Coverage

## Context

- `.config/checks/coverage/coverage.toml` measures the nine package `src` trees and fails below 95.
- ETHOS's behaviour gate selects the files that owe coverage from its code classifier: every Python
  file that is not a test and has no role. Run on this repository, it selects 748 files, all of them
  under the package `src` trees; that is the set the coverage settings measure.
- Three groups of Python files fall outside it, each by a role in `.gitattributes`:
  - `examples/**` is `docs`. 42 of the 46 catalogued examples run in the proof through their module
    form and must exit 0; 3 are checked as source; 1 needs the service stacks and runs only in the
    opt-in services suite.
  - `packages/di-effect-core/hatch_build.py` is `tooling`. It runs in hatchling's build environment,
    and two unit tests load it by path.
  - `noxfile.py` is `tooling`. Nox runs it for every check session, and the tests under
    `tests/unit/repository/` import it and test what it declares, its audit policy included.
- The first two lines carry their reason in a comment; the third carries none.

## Goals / Non-Goals

Goal: each role that takes a Python file out of the coverage floor says why, beside the role.

Non-goals: a coverage floor for examples or tooling, a change to any role or to the coverage
settings, and a decision record: the role and its reason are one declaration and belong together.

## Decisions

**D1. Keep the scope; record the missing reason.** The floor already binds exactly the files that
ETHOS's paradigm says owe behaviour evidence, and each group outside it has evidence of the kind its
role asks for. A floor over examples would measure documentation as product, and coverage.py has one
`fail_under` for all measured source, so it would also move the product's number.

**D2. The reason lives in `.gitattributes`.** The role is declared there, and the other two reasons
are already there. A second record elsewhere would repeat it.

## Risks / Trade-offs

- A new top-level Python file without a role owes coverage that the settings do not measure. The
  behaviour gate then refuses it, which is the intended signal, not a silent gap.

## Verification

- `git check-attr ethos-role -- noxfile.py` still answers `tooling`.
- The full proof passes on the archive commit.
