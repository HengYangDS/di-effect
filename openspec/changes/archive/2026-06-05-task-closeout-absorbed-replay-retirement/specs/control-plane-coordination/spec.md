# Spec

---

## MODIFIED Requirements

### Requirement: Explicit Task Closeout Reuses Local Integration And Cleanup Helpers

Mutating local-first task closeout MUST prune stale worktree metadata before deciding whether a
landed task branch still has an active worktree binding. It MUST also treat Git-confirmed empty
replay commits as already absorbed by the current integration tree when the local integration pass
has otherwise completed without conflict.

#### Scenario: closeout skips absorbed replay commit and retires source worktree

- GIVEN local `task/example-fix` has one source commit whose final file effect already exists in
  local `dev` through different commits
- AND `git cherry` still reports the source commit as non-patch-equivalent
- AND `git cherry-pick` stops during closeout because the selected replay commit is now empty
- WHEN the operator runs `di-effect repo task-branch closeout task/example-fix --delete`
- THEN the runtime MUST skip the empty replay commit through Git's cherry-pick sequencer
- AND it MUST complete the local integration pass without creating an empty commit
- AND it MUST retire the clean source task worktree
- AND it MUST archive the source task ref before deleting the local ref
- AND it MUST preserve non-empty cherry-pick conflicts as closeout failures
