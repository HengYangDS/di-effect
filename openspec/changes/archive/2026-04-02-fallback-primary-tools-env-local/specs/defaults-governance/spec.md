# Delta for defaults-governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Linked Task Worktrees Reuse Primary Tools Env Local Overlay

Repo env helpers MUST reuse the primary worktree `.config/env/tools/.env.tools.local` overlay for a
linked task worktree when that task worktree does not define its own local tools env file.

#### Scenario: task worktree falls back to primary tools local before tracked example

- GIVEN an operator runs a repo tool entrypoint from a linked `task/*` worktree
- AND that task worktree does not contain `.config/env/tools/.env.tools.local`
- AND the primary worktree for the same repository contains that local tools env file
- WHEN repo env helpers resolve the canonical tools env path or repo env defaults
- THEN they MUST reuse the primary worktree local tools env before falling back to
  `.config/env/tools/.env.tools.example`
- AND tracked example values MUST still remain available as fallback defaults for keys missing from
  the primary local overlay

#### Scenario: task worktree local overlay remains authoritative

- GIVEN a linked `task/*` worktree defines its own `.config/env/tools/.env.tools.local`
- WHEN repo env helpers resolve the canonical tools env path or repo env defaults
- THEN the current task worktree local overlay MUST remain authoritative
- AND the primary worktree local overlay MUST NOT override it
