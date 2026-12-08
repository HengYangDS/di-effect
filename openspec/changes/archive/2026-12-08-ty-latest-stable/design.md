# Design

## Context

The root `pyproject.toml` declares the check tools in the `check` dependency group with exact
versions, so that every checkout runs the same linters and checkers. Resolving the lock keeps each
of them, because an exact specifier admits one version. The proposal states why the type checker
fell behind; this design records how it is moved and how the rule is stated.

## Goals / Non-Goals

**Goals:**

- The type checker is at its latest stable release outside the cooldown.
- The supply requirement says that an exact version in a manifest is held to that rule.

**Non-Goals:**

- Replacing the exact pins with ranges, or adding an automatic check of exact pins.

## Decisions

### D1 — Move the pin to 1.2.0 and keep it exact

The check tools stay exact, because a linter or type checker that changes between two checkouts
changes the verdict of the same source. Moving the pin by hand is the cost of that choice, and the
new scenario makes it part of every supply refresh.

### D2 — State the rule as a scenario of the existing requirement

The requirement already covers pinned tools; an exact version in a manifest is one more form of a
pin. A scenario under the same requirement says so without a second requirement that would restate
the cooldown.

## Risks / Trade-offs

- ty 1.x may report findings that 0.0.114 did not on code written later. The `types` session reports
  them and does not suppress them, so they surface in the proof of that code.
- An exact pin can fall behind again before the next refresh. The scenario makes the next refresh
  check it; an automatic check is left out of this Change.
