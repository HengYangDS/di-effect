# Design

## Context

See `proposal.md` for why and the spec delta for the obligation. ETHOS's static gate runs Ruff with
`--isolated --ignore-noqa --line-length 100 --select E,F,B,I,UP`; its own specification says a
repository's ignores cannot narrow that selection and that it reads only the target version and the
import style from the repository's configuration. The ETHOS product session confirmed this on
2026-12-09 from its specification and its gate's source. The repository's configuration sets
`line-length = 100` and ignored `E501`.

## Goals / Non-Goals

**Goals:**

- One verdict for an overlong line, whether the local lint session or the gate reads it.

**Non-Goals:**

- Changing the gate's rule selection, which ETHOS owns.
- Aligning every other Ruff rule the repository selects; the gate selects fewer rules than the
  repository, so only an ignore can make the two disagree, and `E501` is the only ignored rule the
  gate selects.

## Decisions

### D1 — Remove the ignore rather than keep a local exception

The gate refuses an overlong line whatever the repository declares, so the ignore changes nothing
but the local verdict. Removing it makes the declaration true. On the current tree the repository's
Ruff check with `E501` enabled reports no finding, so no source file changes.

### D2 — A capability of its own for the repository's checks

No existing capability owns what the repository's check sessions enforce: `package-isolation`
covers package shape and dependency supply. A small `repository-checks` capability holds this
requirement, and is where a later rule about the check configuration belongs.

## Risks / Trade-offs

- **An inline `# noqa: E501` would still pass locally.** → The gate ignores `noqa` comments, so a
  local suppression would again split the verdicts. None exists in the tree today; the requirement
  covers it, and a reviewer refuses one.
