# Change Lifecycle Specification

---

## Purpose

OpenSpec change lifecycle semantics: when a change is required, where active work lives, how tasks stay change-local, and when archive becomes authoritative.

---
## Requirements
### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an
OpenSpec change folder before implementation begins, accepted current truth MUST remain under
[`openspec/specs/`](../) `<capability>/spec.md`, and repo-local closeout MUST verify that active
change state actually transitioned to canonical archive state.

#### Scenario: Task status remains synchronized until archive

- GIVEN a change folder under [`openspec/changes/`](../../changes/README.md) `<slug>/`
- WHEN repo-local completeness validation evaluates `tasks.md`
- THEN `State` and `Progress` status lines MUST be present
- AND `Progress` MUST match the checked and total checklist counts
- AND active changes MUST NOT declare `State: archived`

#### Scenario: Completed active tasks direct the contributor to archive

- GIVEN an active change whose `tasks.md` checklist is fully checked
- WHEN repo-local completeness validation runs
- THEN the change MUST fail completeness validation
- AND the failure MUST direct the contributor to `python -m scripts.maintenance.archive_openspec_change <slug> --yes`

#### Scenario: Repo-local archive closeout verifies canonical archive state

- GIVEN official `openspec archive <slug>` reports success
- WHEN repo-local `archive_openspec_change` performs closeout
- THEN the active change directory MUST no longer exist
- AND a canonical archive directory MUST exist under [`openspec/changes/archive/`](../../changes/archive/)
- AND archived `tasks.md` MUST declare `State: archived` and complete progress before closeout succeeds

#### Scenario: Spec patch drift stops repo-local cleanup before state verification

- GIVEN official archive output reports spec header drift and no state change
- WHEN repo-local `archive_openspec_change` classifies that result
- THEN it MUST fail before repo-local cleanup runs
- AND it MUST suggest `--skip-specs` only when live specs are already synchronized elsewhere

### Requirement: Archive Closeout Preserves Archived Markdown Link Validity

Repo-local OpenSpec archive closeout MUST preserve valid repo-relative Markdown links after an
active change moves into the canonical archive path.

#### Scenario: archived change rewrites repo-root relative links after path transition

- GIVEN an active change document contains Markdown links that correctly target repo-root surfaces
  from `openspec/changes/<slug>/`
- WHEN repo-local archive closeout moves that change under `openspec/changes/archive/<date-slug>/`
- THEN the archived Markdown MUST rewrite those repo-root relative link targets so they still
  resolve from the archived path
- AND change-local links that remain valid inside the archived change directory MUST stay unchanged
- AND archive closeout MUST NOT succeed while leaving those moved repo-root relative links broken
