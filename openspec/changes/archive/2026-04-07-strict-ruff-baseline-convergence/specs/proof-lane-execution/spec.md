# Delta for proof-lane-execution

______________________________________________________________________

## ADDED Requirements

### Requirement: Full Policy Pydoclint Reuses Available Diff Scope

`run_policy` MUST reuse available changed-file scope for the `pydoclint` policy
step and MUST NOT fall back to repo-wide docstring lint when the current
worktree diff is known and contains no eligible Python targets.

#### Scenario: full policy with docs-only diff skips pydoclint

- GIVEN `python -m scripts.run.run_policy --mode full` resolves changed files
  for the current worktree
- AND the resolved diff contains only non-Python changes such as docs or config
  files
- WHEN the policy step graph is assembled
- THEN `Check pydoclint` MUST NOT be emitted
- AND the proof lane MUST NOT widen to repo-wide `pydoclint` solely because no
  eligible Python targets were touched

#### Scenario: unavailable diff keeps full-scope fallback available

- GIVEN the policy lane cannot resolve changed files for the current worktree
- WHEN the `pydoclint` step is assembled
- THEN the lane MAY keep the standalone full-scope fallback path
- AND proof closure MUST still prefer running the gate over silently skipping it
