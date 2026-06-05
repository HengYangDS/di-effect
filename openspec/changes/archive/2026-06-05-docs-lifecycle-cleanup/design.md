# Design: Docs Lifecycle Cleanup

---

## Boundary

The behavior stays inside the existing `document-lifecycle` capability. The runtime change belongs
to docs quality governance, while archive-candidate queue routing stays in the repo docs governance
surface that already owns the queue dry-run and gate orchestration.

---

## Decisions

- Use `.config/tooling/docs/governance.toml` as the freshness class source so docs freshness budgets
  remain data-driven.
- Treat `archive` path segments and `Status` values of `Archived`, `Superseded`, or `Deprecated` as
  historical exclusions from active freshness checks.
- Prefer Markdown metadata bullets over frontmatter when both define the same field because the
  governed docs metadata block is the visible authored lifecycle declaration.
- Resolve changed-only scope through the sanctioned repo runtime changed-scope surface instead of
  direct low-level git changed-file readers.
- Keep generated docs registry and catalog projections synchronized after status reclassification.

---

## Validation Strategy

- Unit tests cover stale metadata, missing metadata, archived exclusions, Markdown/frontmatter
  precedence, report output, changed-scope selection, and class specificity.
- Docs gates validate registry/catalog consistency, active doc links, markdown quality, freshness,
  and archive-candidate queue dry-run behavior.
