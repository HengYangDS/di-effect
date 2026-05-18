# Design: Scoped Design-Prep Resolutions

## Context

Design-prep terminal accounting already projects the retained quarry into terminal dispositions, but
the resolution policy accepted only exact `path` rows. That shape is too costly for surfaces where
the decision is inherently scoped, for example a retired top-level executable tree.

## Decisions

1. Reuse the existing `[[resolution]]` table instead of adding a second policy file.
1. Require each row to declare exactly one selector: `path` or `path_prefix`.
1. Normalize `path_prefix` with the same relative-path rules as `path`, then store it with a
   trailing slash.
1. Apply resolution rules with deterministic specificity: exact path first, then longest matching
   prefix.
1. Keep the terminal and slice commands read-only. They may project scoped decisions into reports,
   but they MUST NOT mutate the retained design-prep worktree.

## Non-Goals

- No glob syntax. Prefixes are enough for the current stale-surface closures and are easier to
  review than shell-style patterns.
- No automatic absorption. Scoped resolution records decisions; it does not copy quarry material
  into `dev`.
- No deletion of `task/kernel-convergence-design-prep`. The retained worktree remains available as
  historical quarry until an explicit follow-up closeout decision.

## Validation

- Unit tests cover exact-path compatibility, prefix application, duplicate selector errors, and
  exact-path precedence over prefix matches.
- CLI smoke checks verify `design-prep-resolutions`, `design-prep-terminal`, and
  `design-prep-slices` reports after the policy update.
