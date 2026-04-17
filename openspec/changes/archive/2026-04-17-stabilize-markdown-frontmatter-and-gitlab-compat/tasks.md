# Tasks: Stabilize Markdown Frontmatter And GitLab Compat

---

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-04-17

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions and boundary choices.

---

## Implementation

- [x] 1.1 Protect and restore one valid leading YAML frontmatter block in the repo markdown formatter.
- [x] 1.2 Add regression coverage for frontmatter preservation and missing-closing behavior.
- [x] 1.3 Add a tracked GitLab arm64 Python 3.7/3.8 `duckdb` constraint overlay.
- [x] 1.4 Sync the generated GitLab CI file from the tracked template.

---

## Validation

- [x] 2.1 Run targeted unit tests for markdown formatting and CI template consistency.
- [x] 2.2 Run `python -m scripts.checks.check_ci_template_consistency`.
- [x] 2.3 Run the broader changed-only policy/compliance/OpenSpec validation and update status.
