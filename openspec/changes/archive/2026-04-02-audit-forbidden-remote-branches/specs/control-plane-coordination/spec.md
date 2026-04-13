# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Local Branch Promotion Uses a Dedicated Integration Worktree

Local branch integration and release promotion MUST run through one dedicated linked integration
worktree so the primary checkout stays on the canonical integration branch and remains a
coordination-only root. Internal replay and fast-forward git plumbing for that promotion path MUST
isolate repository hook execution so local hook side effects cannot mutate the worktree during
integration itself. Local branch-publication guards, local audit surfaces for forbidden published
remote-tracking refs, and reviewed promotion checks for the tracked
`submit/* -> dev -> master` lifecycle MUST derive branch-role decisions from the same canonical
evaluator so local-first and hosted collaboration cannot drift.

#### Scenario: local audit surfaces forbidden published remote residue

- GIVEN locally tracked remote refs include published `task/example-fix` or `integration/dev`
- WHEN `python -m scripts.git.audit_forbidden_remote_branches` runs
- THEN the report MUST classify those refs as forbidden published remote branches
- AND it MUST recommend the canonical `git push <remote> --delete <branch>` cleanup command
- AND it MUST NOT require network access, fetch, prune, or remote mutation

#### Scenario: strict audit fails closed while preserving the report

- GIVEN the local audit finds at least one forbidden published remote branch
- WHEN `python -m scripts.git.audit_forbidden_remote_branches --strict` runs
- THEN the command MUST still write the machine-readable report
- AND it MUST return non-zero
