# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Experiment Lanes Retain Autonomous Evidence Artifacts

Experiment lanes MUST retain enough local artifacts for humans and agents to repeat the hypothesis,
candidate generation, comparison, winner decision, loser disposition, audit, and retrospective
without relying on chat memory or terminal scrollback.

#### Scenario: retained plan precedes autonomous candidate selection

- GIVEN an experiment lane is opened for autonomous or semi-autonomous PoC work
- WHEN the coordinator initializes the lane
- THEN the lane MUST write a retained plan artifact under `var/artifacts/experiments/<slug>/`
- AND the plan MUST include hypothesis, success criteria, evaluation rubric, planned candidates or
  matrix axes, and the artifact refs that subsequent reports will use
- AND a single-candidate lane MUST include an explicit single-candidate justification before it can
  satisfy comparison readiness

#### Scenario: bounded matrix creates local task candidates

- GIVEN a lane declares repeated matrix axes such as data model and execution timing
- WHEN the matrix is expanded
- THEN every expanded candidate MUST use a local `task/<slug>/candidate/<candidate>` branch
- AND the expansion MUST be capped by an explicit maximum candidate count
- AND the matrix command MUST write a retained matrix artifact before the lane is compared

#### Scenario: comparison records absorption metrics

- GIVEN candidate task branches exist for an experiment lane
- WHEN the comparison report is built
- THEN the report MUST include retained evidence state, policy state, selection state, changed path
  counts, proof/docs/spec path counts, additions, deletions, risk labels, and absorption risk
- AND the report MUST remain read-only over refs, worktrees, OpenSpec state, and control-plane state

#### Scenario: strict audit requires retained decision context

- GIVEN a winner candidate is selected
- WHEN strict experiment audit runs
- THEN readiness MUST require a valid plan, retained candidate evidence, a retained comparison
  decision naming the winner, no remote candidate publication gaps, and complete loser dispositions
- AND strict audit MUST reject a single-candidate lane unless the plan includes the retained
  justification

#### Scenario: retrospective closes the evidence loop

- GIVEN an experiment lane has produced comparison and audit evidence
- WHEN the coordinator records the lane retrospective
- THEN the retrospective MUST write retained JSON and Markdown artifacts under
  `var/artifacts/experiments/<slug>/`
- AND the retrospective MUST reference plan, status, comparison, audit, and retrospective artifact
  paths
- AND the retrospective MUST NOT replace OpenSpec, ADR, DEC, task closeout, or `submit/*` review
  authority when those records are required
