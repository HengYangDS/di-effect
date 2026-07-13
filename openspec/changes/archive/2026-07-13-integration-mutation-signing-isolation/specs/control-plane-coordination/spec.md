# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Local Branch Promotion Uses a Dedicated Integration Worktree

Local branch integration and release promotion MUST run through one dedicated linked integration
worktree so the primary checkout stays on the canonical integration branch and remains a
coordination-only root. Internal replay and fast-forward git plumbing for that promotion path MUST
isolate repository hook execution so local hook side effects cannot mutate the worktree during
integration itself. Those same hook-isolated internal mutations MUST disable commit signing through
a process-local Git configuration override so host signing availability cannot block synthetic
replay, archive-normalization, or fast-forward mutations. Ordinary developer Git mutations MUST
retain their configured signing behavior. Local branch-publication guards, local audit surfaces for
forbidden published remote-tracking refs, and reviewed promotion checks for the tracked
`submit/* -> dev -> master` lifecycle MUST derive branch-role decisions from the same canonical
evaluator so local-first and hosted collaboration cannot drift.

#### Scenario: internal integration mutation isolates hooks and signing

- GIVEN a developer host config enables `commit.gpgsign=true`
- AND task-branch integration performs an internal replay, archive-normalization commit, or
  fast-forward mutation through the dedicated integration worktree
- WHEN the internal Git command is constructed
- THEN it MUST set an isolated `core.hooksPath`
- AND it MUST set `commit.gpgsign=false` only for that process invocation
- AND it MUST NOT modify global or repository Git configuration

#### Scenario: local audit surfaces forbidden published remote residue

- GIVEN locally tracked remote refs include published `task/example-fix` or `integration/dev`
- WHEN `di-effect repo branch audit-forbidden-remote` runs
- THEN the report MUST classify those refs as forbidden published remote branches
- AND it MUST recommend the canonical `git push <remote> --delete <branch>` cleanup command
- AND it MUST NOT require network access, fetch, prune, or remote mutation

#### Scenario: strict audit fails closed while preserving the report

- GIVEN the local audit finds at least one forbidden published remote branch
- WHEN `di-effect repo branch audit-forbidden-remote --strict` runs
- THEN the command MUST still write the machine-readable report
- AND it MUST return non-zero
