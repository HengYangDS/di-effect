# Delta for change-lifecycle

---

## RENAMED Requirements

### Requirement: official archive runs live-spec retention guard after success

- FROM: official archive runs live-spec retention guard after success
- TO: official archive runs live-spec scope and scenario guard after success

---

## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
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
- AND the failure MUST direct the contributor to
  `di-effect repo openspec official archive <slug> --yes`

#### Scenario: Repo-local archive closeout verifies canonical archive state

- GIVEN official `openspec archive <slug>` reports success
- WHEN repo-local archive closeout validation runs after official archive
- THEN the active change directory MUST no longer exist
- AND a canonical archive directory MUST exist under
  [`openspec/changes/archive/`](../../changes/archive/)
- AND archived `tasks.md` MUST declare `State: archived` and complete progress before closeout
  succeeds

#### Scenario: Spec patch drift stops archive closeout before state verification

- GIVEN official archive output reports spec header drift and no state change
- WHEN repo-local archive closeout validation classifies that result
- THEN it MUST fail before repo-local cleanup runs
- AND it MUST suggest `--skip-specs` only when live specs are already synchronized elsewhere

#### Scenario: Fileless active change shells are residue, not active lifecycle state

- GIVEN the current checkout contains `openspec/changes/<slug>/` directories with no files
- WHEN maintainers inspect lifecycle state or run repo-local cleanup
- THEN those directories MUST be treated as workspace residue rather than canonical active change
  state
- AND repo-local cleanup MAY remove only the fileless shell directories
- AND file-backed active changes MUST remain untouched

#### Scenario: Archived task state is validated after archive

- GIVEN a change directory exists under `openspec/changes/archive/`
- WHEN `di-effect repo openspec archive-layout --check` evaluates that archive
- THEN the archived `tasks.md` MUST declare `State: archived`
- AND it MUST include complete `Progress` that matches checked and total checklist counts
- AND deferred downstream work MUST NOT appear as unchecked archived checklist items

#### Scenario: official archive runs live-spec scope and scenario guard after success

- GIVEN `di-effect repo openspec official archive <slug> --yes` reports upstream success
- WHEN the repository wrapper completes the archive invocation
- THEN it MUST run `di-effect repo openspec check live-spec-diff`
- AND the wrapper MUST fail when that guard reports out-of-scope live spec edits or accidental live
  scenario deletion
- AND the wrapper MUST preserve the official archive output before reporting guard failure
