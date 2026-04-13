# Design: Speed up compat import runtime

______________________________________________________________________

## Context

The compat-import checker is a full-surface static scan. On every run it reads each Python file,
parses it, traverses the tree to collect import findings, traverses the same tree again for
typing-alias attribute violations, traverses it yet again for stdlib-alias attribute violations,
and then calls the inline `python -c` resolver even for files that do not contain `-c`.

Local timing before this change showed the direct checker averaging about `5.855s` across repeated
runs. That is structurally out of proportion to the actual semantic work, because most repository
files do not contain compat-policy tokens at all and most files do not need inline payload
resolution.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- preserve the same compat-import findings while reducing needless parse and walk work
- keep full-mode and changed-only scan boundaries unchanged
- reduce long-tail cost from inline-payload discovery on irrelevant files

**Non-Goals:**

- redesign compat policy rules or dependency enforcement
- add new process-level parallelism for this checker

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec validate --changes`
  - `openspec archive <slug>`

- Repo-local extensions retained:

  - `scripts/checks/check_compat_imports.py`
  - `di_effect_tooling.repo.compat_imports_policy`
  - `di_effect_tooling.repo.python_ast_scan`

- Rejected parallel workflow:

  - a new dedicated worker lane for compat-import scanning, because the checker still had single
    process structural waste available first

______________________________________________________________________

## Decisions

- Decision: skip AST parsing for files that cannot match the policy.
  Build a text-hint set directly from the compat policy constants and return early when a file
  lacks every relevant token.
- Decision: keep one main tree walk for import analysis.
  Collect typing aliases, stdlib alias maps, and attribute nodes during one primary traversal, then
  evaluate alias-based attribute violations from the collected attribute list.
- Decision: gate inline `python -c` discovery on outer-source text.
  Only run the expensive inline payload resolver when the file contains `-c`, because the resolver
  cannot produce a match without that token being present in source.
- Decision: keep scan roots and violation ordering unchanged.
  This round only changes execution shape; it does not change which files are scanned or which
  violations take precedence.

______________________________________________________________________

## Risks / Trade-offs

- Risk: an incomplete text-hint set could hide valid violations.
  Mitigation: derive hints from the same policy constants that define violations and keep regression
  tests for irrelevant-file short-circuiting.
- Risk: collapsing repeated walks could change alias-based attribute findings.
  Mitigation: preserve alias collection semantics and keep existing alias attribute tests plus a new
  single-walk regression.
- Risk: inline script heuristics could miss valid `python -c` checks.
  Mitigation: gate only on literal `-c`, which is required by the existing resolver contract.

______________________________________________________________________

## Migration Plan

- add policy-derived text hints and early exit for irrelevant files
- collapse repeated AST walks into one primary pass plus collected attribute evaluation
- gate inline payload discovery behind `-c` presence
- validate unit tests, Ruff, repeated direct timing, and policy lanes before archive

______________________________________________________________________

## Open Questions

- None.
