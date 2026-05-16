# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Agent-facing continuation tooling MUST expose retained design-prep state as bounded, read-only
evidence that can be mined without merging the retained worktree.

#### Scenario: design-prep extraction ledger classifies retained quarry paths

- GIVEN a repository retains `task/kernel-convergence-design-prep` as dirty target-design quarry
- WHEN an agent invokes `di-effect repo task-branch design-prep-ledger`
- THEN the command MUST write a read-only extraction ledger with per-path classification counts
- AND it MUST compare dirty design-prep paths with current `dev` to identify already absorbed
  material
- AND it MUST classify post-LTS/P312 target material separately from current py36-compatible
  candidates
- AND it MUST NOT mutate worktrees, branches, OpenSpec files, or design-prep files
