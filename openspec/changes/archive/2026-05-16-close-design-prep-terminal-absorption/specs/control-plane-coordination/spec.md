# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Worktree Residue Audit Classifies Cleanup Candidates Conservatively

Repository-local worktree residue audits MUST provide an explicit dry-run/apply command that removes
only low-risk residue while keeping protected and review-required paths visible.

#### Scenario: empty non-git sibling residue can be removed explicitly

- GIVEN a repo-named sibling directory is not registered as a worktree
- AND it does not contain `.git`
- AND it is empty
- WHEN `di-effect repo cleanup worktree-residue --apply` runs
- THEN the command MUST remove that directory
- AND the command MUST write a report listing removed paths
- AND registered worktrees and unregistered Git directories MUST NOT be removed

### Requirement: Handoff And Capsule Carriers Stay Bounded

Agent-facing continuation tooling MUST account for every retained design-prep dirty path before the
quarry can be considered ready for retirement.

#### Scenario: design-prep terminal account closes the unbounded quarry

- GIVEN the design-prep extraction ledger has classified dirty quarry paths
- WHEN an agent invokes `di-effect repo task-branch design-prep-terminal`
- THEN the command MUST write a read-only terminal account with disposition counts for all ledger
  classifications
- AND it MUST separate already absorbed, useful design fact, py36 candidate, post-LTS deferred, and
  rejected material
- AND it MUST report whether the retained dirty worktree is ready for deletion
- AND it MUST NOT mutate worktrees, branches, OpenSpec files, or design-prep files
