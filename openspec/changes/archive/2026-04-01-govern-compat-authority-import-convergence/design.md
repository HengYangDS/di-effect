# Design: govern-compat-authority-import-convergence

______________________________________________________________________

## Context

`compat_capability_authority` and `compat_imports` currently model two halves of the same rule:
canonically owned compatibility capabilities should be called directly, and raw providers should not
remain as parallel surfaces in governed code.

The gap is that the two policy files have no machine-checked convergence. Maintainers can add or
change an authority entry without proving the raw provider imports were also blocked.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Keep the authority catalog and compat import bans aligned automatically.
- Make the authority catalog the place where canonical capability ownership and required raw-import
  bans are reviewed together.
- Preserve the existing compat-import checker entrypoint while strengthening its policy-drift
  behavior.

**Non-Goals:**

- Replace the compat import checker with a new proof lane.
- Rework how the repo scans Python files for disallowed imports.

______________________________________________________________________

## Decisions

- Add structured `authority.import_policy` metadata to compat authorities for the raw runtime,
  stdlib, stdlib-symbol, backport, and script-TOML imports that must remain banned.
- Keep `stdlib_same_name` convergence derived from the authority kind and canonical module name,
  rather than adding duplicate explicit metadata for that case.
- Fail convergence inside `check_compat_imports` so import scanning and import-policy drift stay in
  one proof surface.

______________________________________________________________________

## Risks / Trade-offs

- The authority catalog becomes more verbose.
  Mitigation: that verbosity is the reviewed source of truth for why a compat capability forbids
  parallel raw imports.
- One check now reports both source violations and policy drift.
  Mitigation: both findings belong to the same invariant, and the report keeps them in separate
  sections.

______________________________________________________________________

## Migration Plan

- Add import-governance metadata to the existing compat authorities.
- Fill current raw-import coverage gaps in `compat_imports.toml`.
- Add targeted tests for newly covered raw imports and for policy drift detection.
