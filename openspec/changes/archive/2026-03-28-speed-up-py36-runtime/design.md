# Design: Speed up py36 runtime

______________________________________________________________________

## Context

The py36 compatibility check is structurally simple but operationally expensive: for each scanned
file it first parses under the host interpreter, then parses again with Python 3.6 feature rules,
and finally walks the resulting tree through several overlapping helpers. Local timing showed the
cost split was dominated by repeated AST analysis rather than file discovery.

The governing invariant is unchanged: full policy mode must still validate every file in the py36
surface, and changed-only mode must keep its existing scope logic. The redesign only removes
redundant work inside one checker invocation.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- preserve py36 compatibility findings while reducing per-file parse and walk count
- keep the existing changed-only and full-scan surface boundaries intact
- retain safe fallback behavior on runtimes that do not support `ast.parse(..., feature_version=6)`

**Non-Goals:**

- add new diff-scoping rules to the checker
- parallelize the checker with a new worker model in this round

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec validate --changes`
  - `openspec archive <slug>`

- Repo-local extensions retained:

  - `scripts/checks/check_py36_compat.py`
  - `scripts.run.run_policy`
  - `di_effect_tooling.repo.python_ast_scan`

- Rejected parallel workflow:

  - a py36-specific policy runner or parallel subprocess lane, because it would add another runtime
    dialect before exhausting single-process structural waste

______________________________________________________________________

## Decisions

- Decision: one py36 parse is enough when the host runtime supports syntax downleveling.
  On Python 3.8+, parse directly with `feature_version=6` and reuse that tree for all subsequent
  checks.
- Decision: older runtimes keep the existing fallback semantics.
  On Python versions without `feature_version`, parse once with the host interpreter and keep the
  current manual compatibility checks.
- Decision: import context and annotation checks should be consolidated.
  Future-annotations detection, import alias collection, and annotation compatibility checks should
  share the same tree traversal context instead of walking the same tree through several helpers.
- Decision: file discovery is not the primary hotspot here.
  The checker should keep the simpler existing full-scan enumeration path in this round rather than
  introducing a git-backed fast path with negligible payoff.

______________________________________________________________________

## Risks / Trade-offs

- Risk: `feature_version=6` could change parse behavior for edge syntax cases.
  Mitigation: keep targeted regression tests for accepted and rejected syntax classes.
- Risk: consolidating helper passes could accidentally change first-hit ordering.
  Mitigation: preserve the previous issue precedence: future annotations, PEP 604, PEP 585, then
  runtime generic incompatibility.
- Risk: optimization gains may still leave py36 as a top full-mode step.
  Mitigation: land the structural reduction first and use the new timing data to decide whether
  parallelization or further specialization is justified.

______________________________________________________________________

## Migration Plan

- replace the double-parse path with one py36-aware parse helper
- collapse repeated tree walks into one import-context pass plus one annotation pass
- validate targeted unit tests, Ruff, direct timing, and policy lanes before archive

______________________________________________________________________

## Open Questions

- None.
