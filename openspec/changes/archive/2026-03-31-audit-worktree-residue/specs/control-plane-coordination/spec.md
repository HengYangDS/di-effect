# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Worktree Residue Audit Classifies Cleanup Candidates Conservatively

Repository-local worktree residue audits MUST classify repo-named sibling directories and temp
residue conservatively so protected worktrees stay visible, review-only candidates are not deleted
implicitly, and only low-risk temp leftovers surface as `safe_to_delete`.

#### Scenario: registered worktrees stay protected in the audit report

- GIVEN the repository has registered worktrees from `git worktree list --porcelain`
- WHEN `python -m scripts.maintenance.audit_worktree_residue` runs
- THEN each registered worktree path MUST appear as `protected`
- AND the audit MUST include the linked branch name when that metadata is available

#### Scenario: unregistered git sibling directories stay review-only

- GIVEN a repo-named sibling directory contains `.git`
- AND that path is absent from the registered worktree set
- WHEN `python -m scripts.maintenance.audit_worktree_residue` runs
- THEN the audit MUST classify that directory as `review`
- AND it MUST NOT classify that directory as `safe_to_delete`

#### Scenario: stale temp residue becomes safe only without process references

- GIVEN a repo-named temp directory is not a git checkout
- AND it is empty or older than the configured stale-age threshold
- WHEN `python -m scripts.maintenance.audit_worktree_residue` runs
- THEN the audit MAY classify that directory as `safe_to_delete`
- BUT only when no running process command line references that path
