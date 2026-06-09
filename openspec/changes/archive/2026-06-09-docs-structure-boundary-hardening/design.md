# Design: Docs Structure Boundary Hardening

---

## Boundary Decision

The implementation extends the existing `di-effect docs check governance structure-boundaries` gate
instead of adding a new checker or directory policy surface. That keeps one owner for docs-source
topology residue:

- docs output roots remain governed by `.config/tooling/repo/artifacts.toml`;
- reviewable generated projections remain governed by the same artifact policy; and
- planning archive filename shape is checked beside the existing archive-root flat-file rule.

## Scope Decision

The sequence filename pattern applies only to `docs/planning/archive/`. As of 2026-06-09, the
repository has other archive roots with different historical naming semantics, so applying the
planning pattern to all archive roots would create a false authority conflict.

## Proof Decision

The canonical Python proof entry remains `di-effect test run`. The onboarding edit does not add a
new test surface; it closes the ambiguity that a failing repo-root `uv run pytest` should be fixed
by turning the root into a uv project.
