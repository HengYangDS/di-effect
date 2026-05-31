# Design: ci-optional-pydantic-residue-guard

## Reuse Decision

Reuse the existing residue-boundary checker. The gap is scan scope, not parser capability:
`_ACTIVE_PYDANTIC1_RE` already catches `pydantic v1`, but `_INCLUDE_PREFIXES` excludes
`.config/ci/`.

## Implementation

- Add `.config/ci/` to the residue-boundary scan prefixes.
- Keep the existing active epoch marker logic unchanged.
- Add a unit test proving `.config/ci/README.md` is retained by `_filter_scan_paths`.
- Add a unit test proving an active `.config/ci/README.md` Pydantic 1 line is reported.
- Rewrite the CI README line to describe terminal `optional-pydantic{,-profile}` proof lanes backed
  by the Pydantic 2 runtime family.
- When the widened full-scope proof exposes adjacent active-residue in skill-proof reporting, use
  the existing `primary` / `authority` terminology rather than preserving a report-only
  `primary-owner` label.

## Risk

The wider scan may expose unrelated residue in `.config/ci/`. A pre-edit search found only the stale
Pydantic split wording. Full-scope proof also exposed existing skill-proof report terminology in the
same active-residue family; that residue is compacted in place because it is proof-surface wording,
not a semantic API migration.
