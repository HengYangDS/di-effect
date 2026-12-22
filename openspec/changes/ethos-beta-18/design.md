# Design: Bind ETHOS 0.2.0-beta.18

## Context

ETHOS releases reach this repository through one pin in `.config/mise/config.toml` and its
lock. ETHOS 0.2.0-beta.18 is the first release that reads `[screen] modules` in
`.ethos/profile.toml`, so beta.16 refuses that section with `extra_forbidden:screen`. The
archived `screen-surface` Change removed the raw screen writes and left the declaration to the
Change that bumps the pin. `test_interpreter_matrix.py` records the release under which the
`behavior` gate's interpreter was read and fails when the pin moves without that reading.

## Goals / Non-Goals

- Goal: the repository runs and is proved under ETHOS 0.2.0-beta.18.
- Goal: `[screen] modules` names the exact modules that write standard output and standard error.
- Non-goal: adopting the ETHOS `CLI Surface` contract, which is not in beta.18.
- Non-goal: moving any other tool pin or the package lock.

## Decisions

### D1. Bind the release directly from beta.16

ETHOS 0.2.0-beta.18 upgrades from 0.2.0-beta.17, 0.2.0-beta.16, 0.2.0-beta.15 and
0.2.0-beta.14 (its changelog), so no intermediate bind is needed. The pin names one exact release
and `mise.lock` holds its platform archives; mise installs beta.18 from the lock. No other tool
pin moves. Beta.18's projected CI template changes one condition in `.github/workflows/ci.yml`;
`ethos lane project --apply` regenerates the file from it.

### D2. Declare the modules that write the screen streams

`[screen] modules` lists the tracked modules that write standard output, standard error or both:
`di_effect_stdlib.presentation` and `di_effect_stdlib.logging.diagnostics` own the shared
rendering and diagnostics; `di_effect_stdlib.logging.output` and `di_effect_stdlib.logging.core`
configure `ConsoleOutput` and the logger on standard output; `di_effect_cli/console.py`,
`di_effect_cli/output.py` and `di_effect_cli/resources/reporting.py` write the CLI's standard
output; `di_effect_cli/errors.py`, `di_effect_cli/resources/commands.py` and
`di_effect_cli/doctor/extensions/inspection.py` hand standard error or standard output to those
writers; `di_effect_cli/doctor/output/writers.py` renders a report through `rich_print`. The
paradigm reports a raw write outside this set and an entry that names no tracked path; today no
file matches its raw forms, so the list is the positive contract of which modules may hold a
write.

### D3. Read the `behavior` interpreter before recording the release

The test asks that the interpreter be read under the bound release first. The full proof's
`behavior` gate runs it; its result names the interpreter, and only then does the test record
beta.18.

## Risks / Trade-offs

- beta.18 adds checks a tree that passed beta.16 may not meet. The full proof finds them; each is
  repaired in this Change only when it is a defect of this tree, and named otherwise.
- The module list is held by review and the paradigm scan; a new module that writes a stream
  must be added to it. The interpreter reading rests on one proof run; a later release reads it
  again, as the test asks.

## Verification

The repository's tests and checks pass on the lane, the Screen Surface scan of the lane reports
no gap, and the full proof of the archive head passes under beta.18.
