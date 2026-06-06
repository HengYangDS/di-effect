# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Experiment Lanes Coordinate Candidate Task Worktrees

The control-plane coordination model MUST support bounded experiment lanes for PoC work that needs
multiple candidate implementations before final task closeout. Experiment lanes MUST remain
subordinate to OpenSpec change authority, local control-plane task state, and the existing `task/*`,
`integration/*`, and `submit/*` branch-role contract.

#### Scenario: experiment brief gates candidate mutation

- GIVEN a governed change needs competing PoC candidates before implementation
- WHEN the coordinator opens an experiment lane
- THEN the change design MUST include an experiment brief with the question, baseline ref, candidate
  list, timebox, metrics, required proof commands, and promotion criteria
- AND candidate mutation MUST NOT begin until the brief names the authority surface that will record
  the winner or rejection decision

#### Scenario: candidates stay inside task branch authority

- GIVEN an experiment lane has multiple candidate implementations
- WHEN candidate worktrees are created
- THEN each candidate MUST use a `task/*` branch and linked task worktree
- AND candidate branches MUST NOT introduce new public branch roles such as `poc/*`, `experiment/*`,
  or `trial/*`
- AND candidate branches MUST NOT be published remotely as review branches

#### Scenario: comparison evidence is retained before winner selection

- GIVEN candidate worktrees have produced proof results
- WHEN the coordinator compares candidates
- THEN the comparison MUST reference retained evidence under `var/evidence/` or `var/artifacts/`
- AND the comparison MUST include enough matrix context to distinguish pass, warning, failure,
  migration cost, and known policy gaps without relying on transient terminal output
- AND chat-only summaries MUST NOT be sufficient to choose a winner

#### Scenario: read-only report precedes experiment mutation

- GIVEN an experiment lane exists for a governed change
- WHEN the coordinator inspects candidate status or comparison readiness
- THEN the report MUST be available through the unified `di-effect` command plane
- AND the report MUST be read-only over local Git state, worktree status, and retained evidence refs
- AND the report MUST identify candidate remote-publication policy gaps without deleting or
  rewriting refs

#### Scenario: closure audit gates winner absorption

- GIVEN an experiment lane has a selected winner candidate
- WHEN the coordinator prepares winner absorption
- THEN the unified command plane MUST provide a read-only closure audit that summarizes candidate
  evidence, remote-publication gaps, selected winner presence, and non-winning candidate
  dispositions
- AND strict audit mode MUST return non-zero unless the lane is ready for winner absorption
- AND the audit MUST write retained JSON under `var/artifacts/experiments/<slug>/` without mutating
  refs, worktrees, OpenSpec, or control-plane state

#### Scenario: winner absorption uses normal closeout

- GIVEN one candidate is selected as the experiment winner
- WHEN the implementation is prepared for closeout or remote review
- THEN the winning candidate MUST be absorbed into the normal task-branch closeout path
- AND any remote review MUST use the existing `submit/*` export path
- AND the experiment lane MUST record the winner decision in the OpenSpec change design or a
  relevant decision record when contract authority changes

#### Scenario: losing candidates close as evidence

- GIVEN one or more candidate worktrees are not selected
- WHEN the experiment lane closes
- THEN each non-winning candidate MUST receive an explicit disposition such as `rejected`,
  `superseded`, or `deferred`
- AND the disposition MUST include a reason and evidence reference
- AND clean unlanded candidate worktrees MUST be preserved or retired through the existing
  task-worktree retirement policy rather than deleted silently
