# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Control-plane handoff, board, awareness, and capsule carriers MUST remain bounded previews with
artifact references for deep recovery.

#### Scenario: retained design-prep worktree is monitored without blocking

- GIVEN a repository has an intentionally retained dirty design-prep worktree
- AND no ordinary dirty peer task or integration worktree requires intervention
- WHEN an agent invokes `di-effect repo autonomy coordination-status`
- THEN `attention.state` MUST report `monitor`
- AND `attention.reason` MUST report `retained-design-prep-worktree`
- AND the command MUST continue to expose the dirty design-prep worktree in the bounded worktree
  summary

#### Scenario: ordinary dirty peer worktree still requires attention

- GIVEN a repository has a dirty non-current task or integration worktree that is not design-prep
- WHEN an agent invokes `di-effect repo autonomy coordination-status`
- THEN `attention.state` MUST report `attention-required`
- AND `attention.reason` MUST report `dirty-peer-worktree`
