# Delta for OpenSpec Validation

---

## MODIFIED Requirements

### Requirement: Workspace Consistency Diagnostics Distinguish Invalid And Transitional States

Repo-local OpenSpec completeness reporting MUST fail impossible active/archive steady states while
explaining valid post-archive workspace transitions without redefining official CLI lifecycle
semantics. Pending lifecycle diagnostics MUST use the real repository worktree/index/untracked
state, not CI or command-plane bound changed-scope manifests that describe already committed diffs.

#### Scenario: Duplicate active and archived change slugs fail validation

- GIVEN one change slug resolves under both `openspec/changes/<slug>/` and
  `openspec/changes/archive/<date-slug>/`
- WHEN `check_openspec_change_completeness` runs
- THEN the check MUST fail
- AND the failure MUST identify the duplicate slug and both lifecycle locations

#### Scenario: Post-archive empty workspaces explain pending lifecycle mutations

- GIVEN no active change directories remain under [`openspec/changes/`](../../../README.md)
- AND the current worktree, index, or untracked files still have pending lifecycle mutations under
  [`openspec/changes/`](../../../README.md)
- WHEN `check_openspec_change_completeness` runs
- THEN the check MUST explain that official `openspec list` reflects post-archive state before
  commit
- AND it MUST NOT fail solely because those lifecycle mutations are still pending in the workspace

#### Scenario: Bound changed-scope archives do not imply a pending workspace

- GIVEN no active change directories remain under [`openspec/changes/`](../../../README.md)
- AND a CI or command-plane bound changed-scope manifest includes archived lifecycle paths from an
  already committed diff
- AND the real worktree, index, and untracked files are clean for those lifecycle paths
- WHEN `check_openspec_change_completeness` runs
- THEN the check MUST NOT report the post-archive pending-workspace advisory solely from the bound
  changed-scope paths
