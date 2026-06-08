# Experiment Lane Runbook

- **Status**: Active
- **Last Updated**: 2026-06-08
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Reference Guides Index](README.md)

Use an experiment lane when the repo needs executable evidence before choosing between competing
implementation paths. Do not use it for routine bug fixes, mechanical refactors, or tasks with one
obvious implementation path.

Experiment candidates are normal local `task/*` branches and linked task worktrees. They are not a
new branch role. `task/*` and `integration/*` remain local-only, and remote review still uses
`submit/*`.

---

## Lifecycle

```text
hypothesis
  -> retained lane plan
  -> candidate task worktrees
  -> candidate PoC proof
  -> comparison report
  -> winner selection
  -> loser dispositions
  -> strict audit
  -> winner absorption
  -> retrospective
```

The lane is complete only when retained artifacts explain the decision without relying on chat
history or terminal scrollback.

---

## Initialize The Lane

Start from the primary checkout on `dev`:

```bash
di-effect repo task-branch experiment-init \
  --experiment-slug kernel-map-probe \
  --hypothesis "explicit registry reduces drift" \
  --success-criterion "changed-range policy passes" \
  --success-criterion "winner keeps absorption risk low" \
  --rubric "policy gaps" \
  --rubric "changed path count" \
  --rubric "proof coverage" \
  --candidate option-a \
  --candidate option-b
```

This writes `var/artifacts/experiments/<slug>/plan.json`. The plan records the hypothesis, success
criteria, evaluation rubric, intended candidates, retained artifact paths, and agent loop steps.

For a single-candidate validation, include a justification:

```bash
di-effect repo task-branch experiment-init \
  --experiment-slug kernel-map-probe \
  --hypothesis "one migration path is available after upstream removal" \
  --success-criterion "policy passes" \
  --rubric "rollback cost" \
  --candidate option-a \
  --single-candidate-justification "the removed upstream API leaves no viable alternative"
```

Strict readiness treats one candidate as comparable only when this justification is retained.

---

## Create Candidates

Create explicit candidates:

```bash
di-effect repo task-branch experiment-create-candidate option-a \
  --experiment-slug kernel-map-probe
di-effect repo task-branch experiment-create-candidate option-b \
  --experiment-slug kernel-map-probe
```

For design-space exploration, expand a bounded matrix:

```bash
di-effect repo task-branch experiment-create-matrix \
  --experiment-slug kernel-map-probe \
  --axis model=explicit,derived \
  --axis timing=eager,lazy \
  --max-candidates 4
```

The matrix command writes `var/artifacts/experiments/<slug>/matrix.json` and creates local candidate
worktrees such as:

```text
task/kernel-map-probe/candidate/model-explicit-timing-eager
task/kernel-map-probe/candidate/model-derived-timing-lazy
```

Do not push candidate branches. If remote review is needed after a winner is absorbed, export a
`submit/*` branch from the finished task path.

---

## Retain Candidate Evidence

Each candidate needs retained evidence under one of these roots:

```text
var/artifacts/experiments/<slug>/<candidate>/
var/artifacts/experiments/<slug>/candidates/<candidate>/
var/evidence/experiments/<slug>/<candidate>/
var/evidence/experiments/<slug>/candidates/<candidate>/
```

Evidence can include focused test summaries, policy outputs, benchmark snippets, design notes, or
other compact proof artifacts. Do not use chat-only summaries as selection evidence.

Inspect status:

```bash
di-effect repo task-branch experiment-status --experiment-slug kernel-map-probe
```

The status report is read-only and writes `var/artifacts/experiments/<slug>/status.json` by default.

---

## Compare And Decide

Run comparison after candidates have evidence:

```bash
di-effect repo task-branch experiment-compare \
  --experiment-slug kernel-map-probe \
  --winner-candidate option-a
```

The comparison report includes evidence state, policy gaps, selection state, changed path counts,
test/docs/OpenSpec path counts, additions, deletions, risk labels, and an absorption risk summary.
It writes `var/artifacts/experiments/<slug>/comparison.json`.

Winner selection is still a human or coordinator decision. The command records decision context; it
does not mutate refs or absorb work.

---

## Dispose Losers

Every non-winning candidate needs an explicit disposition before strict audit passes:

```bash
di-effect repo task-branch experiment-dispose-candidate option-b \
  --experiment-slug kernel-map-probe \
  --disposition superseded \
  --reason "option-a preserves the invariant with fewer changed surfaces" \
  --evidence-ref var/artifacts/experiments/kernel-map-probe/comparison.json
```

Use `--retire-worktree` or `--archive-ref` only when you are ready to run the existing cleanup
policy. Use `--delete` only with one of those cleanup flags.

---

## Audit And Absorb

Run strict audit before absorbing the winner:

```bash
di-effect repo task-branch experiment-audit \
  --experiment-slug kernel-map-probe \
  --winner-candidate option-a \
  --strict
```

Strict readiness requires:

1. a valid `plan.json`,
1. enough candidates or a retained single-candidate justification,
1. retained evidence for each candidate,
1. a retained comparison report that names the selected winner,
1. no remote candidate publication gaps, and
1. valid disposition artifacts for all non-winning candidates.

Absorb the winner through normal task closeout:

```bash
di-effect repo task-branch experiment-absorb-winner option-a \
  --experiment-slug kernel-map-probe \
  --delete
```

For remote review after local absorption, use the existing submit export path:

```bash
di-effect repo task-branch export-submit task/<task-id> --push
```

---

## Retrospective

After audit and absorption, write a retained retrospective:

```bash
di-effect repo task-branch experiment-retrospective \
  --experiment-slug kernel-map-probe \
  --winner-candidate option-a \
  --decision-summary "option-a keeps the contract smaller" \
  --lesson "matrix evidence made the tradeoff visible" \
  --next-step "reuse this rubric for future registry migrations"
```

This writes:

```text
var/artifacts/experiments/<slug>/retrospective.json
var/artifacts/experiments/<slug>/retrospective.md
```

The retrospective is retained evidence. It does not replace OpenSpec, ADR, DEC, or task closeout
authority when those records are required.
