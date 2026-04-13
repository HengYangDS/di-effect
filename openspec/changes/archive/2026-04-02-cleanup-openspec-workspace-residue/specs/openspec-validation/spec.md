# Delta for openspec-validation

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Workspace Consistency Diagnostics Distinguish Invalid And Transitional States

Repo-local OpenSpec completeness reporting MUST fail impossible active/archive steady states while
explaining valid post-archive workspace transitions without redefining official CLI lifecycle
semantics.

#### Scenario: Duplicate active and archived change slugs fail validation

- GIVEN one change slug resolves under both `openspec/changes/<slug>/` and
  `openspec/changes/archive/<date-slug>/`
- WHEN `check_openspec_change_completeness` runs
- THEN the check MUST fail
- AND the failure MUST identify the duplicate slug and both lifecycle locations

#### Scenario: Post-archive empty workspaces explain pending lifecycle mutations

- GIVEN no active change directories remain under [`openspec/changes/`](../../../README.md)
- AND the current workspace still has pending lifecycle mutations under
  [`openspec/changes/`](../../../README.md)
- WHEN `check_openspec_change_completeness` runs
- THEN the check MUST explain that official `openspec list` reflects post-archive state before
  commit
- AND it MUST NOT fail solely because those lifecycle mutations are still pending in the workspace

#### Scenario: Fileless active change shells are removable residue

- GIVEN the current checkout contains `openspec/changes/<slug>/` directories with no files
- WHEN repo-local workspace residue cleanup runs
- THEN it MUST report each fileless change shell path
- AND `--apply` MAY remove only the fileless shell directories from the current checkout
- AND file-backed active changes MUST remain untouched
