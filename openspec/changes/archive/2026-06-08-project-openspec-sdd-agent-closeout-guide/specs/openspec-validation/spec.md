# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: agent closeout guidance preserves local OpenSpec lifecycle order

- GIVEN an agent performs a tracked SDD/OpenSpec change
- WHEN the agent follows repository OpenSpec change workflow guidance
- THEN the workflow MUST require a linked task worktree before tracked edits
- AND it MUST require OpenSpec validation, control-plane audit evidence, official archive, commit,
  and primary-checkout task closeout in that order
- AND unrelated dirty or retained worktrees MUST remain outside cleanup scope
