# Design: Experiment Lane Autonomy Artifacts

---

## Boundary

The change extends the existing experiment lane. It does not add a branch role, workflow authority,
or remote publication path. Candidate mutation remains delegated to existing task worktree helpers,
and winner absorption remains delegated to task closeout.

The new artifacts live under `var/artifacts/experiments/<slug>/`:

- `plan.json`
- `matrix.json`
- `status.json`
- `comparison.json`
- `audit.json`
- `retrospective.json`
- `retrospective.md`
- `dispositions/<candidate>.json`

These paths are retained local evidence. They do not replace OpenSpec, ADR, DEC, or task closeout
when those records own the durable decision.

---

## Command Shape

The command set becomes:

| Command                         | Mutation class                                |
| ------------------------------- | --------------------------------------------- |
| `experiment-init`               | Writes `plan.json`                            |
| `experiment-create-candidate`   | Creates or reuses one local `task/*` worktree |
| `experiment-create-matrix`      | Creates or reuses bounded candidate worktrees |
| `experiment-status`             | Read-only report                              |
| `experiment-compare`            | Read-only report                              |
| `experiment-audit`              | Read-only report                              |
| `experiment-dispose-candidate`  | Writes disposition, optional cleanup          |
| `experiment-absorb-winner`      | Delegates to task closeout                    |
| `experiment-retrospective`      | Writes retrospective artifacts                |

`experiment-create-matrix` accepts repeated `--axis name=value-a,value-b` arguments. The cartesian
product is capped by `--max-candidates` and creates candidate names from axis/value pairs. This
keeps autonomous exploration bounded.

---

## Readiness Rules

Comparison readiness now requires a valid plan. A single-candidate lane can pass only when
`plan.json` records a single-candidate justification.

Strict audit requires:

1. a valid plan,
1. comparable candidate count or single-candidate justification,
1. retained evidence for each candidate,
1. a retained comparison decision that names the selected winner,
1. no remote candidate publication gap, and
1. valid loser dispositions.

This keeps winner absorption evidence-driven without making the tooling choose a winner.

---

## Rejected Alternatives

- A new `experiment/*` branch role was rejected because branch roles are already part of the repo
  contract and `task/*` can represent local candidate execution.
- A chat-only rubric was rejected because closeout evidence must survive context loss.
- Automatic winner selection was rejected because scoring remains a coordinator decision until a
  future policy explicitly defines a deterministic selection algorithm.
