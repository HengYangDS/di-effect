# Design: Dedupe tooling pyproject runtime dependencies

## Context

`packages/di-effect-tooling/pyproject.toml` carries two identical `pyyaml>=5.4` runtime dependency
entries. The duplicate does not express distinct markers or package variants, so it only creates
metadata drift and unnecessary gate churn.

This change stays inside one package metadata surface and does not alter package or module
dependency contracts or runtime behavior.

______________________________________________________________________

## Decisions

1. Keep one canonical `pyyaml` requirement.
   The package should declare the dependency once, in the formatter-owned position produced by the
   current SSOT layout.
1. Avoid widening architecture or proof surfaces.
   The fix is limited to package metadata plus a small `package-isolation` delta that documents the
   canonical single-entry rule.
1. Reuse targeted validation.
   `check_pyproject_layout` confirms canonical formatting and
   `check_module_dependency_contracts` confirms the earlier merge triage did not regress module
   boundaries.

______________________________________________________________________

## Consequences

- The `di-effect-tooling` package metadata becomes canonical again.
- Post-merge quality triage can focus on real regressions instead of duplicate metadata noise.
- No interface, runtime, or migration behavior changes.
