# Universal Gate MVP

## Purpose

Replace hand-maintained gate selection with one compiled gate plan derived from
[`system/pivots.toml`](pivots.toml).

The MVP is intentionally modest. It does not replace existing proof leaves. It resolves changed
paths to claims, compiles the smallest valid proof closure for the current stage, emits a plan,
executes the selected commands, and records escape chronicle entries.

---

## Non-Goals

- Rewriting existing `check_*` and `run_*` commands.
- Introducing a second truth center for OpenSpec, DocOS, RepoOS, MCP, or work-tracking.
- Making `system/generated/` hand-maintained.

---

## Responsibilities

1. Resolve every changed path to exactly one claim by ordered path rules.
1. Expand claim closure into proof closure and projection closure.
1. Filter closure by stage policy.
1. Emit one deterministic execution plan.
1. Record late-detection escape signals when a later stage catches what an earlier stage should own.

---

## Inputs

- `--stage scaffold|edit|commit|push|ci_fast|ci_full|scheduled`
- explicit paths or git-diff-derived paths
- optional `--base` and `--head`
- optional `--all`
- current environment and runtime availability

---

## Outputs

- plan JSON under `var/reports/system/universal_gate/`
- human-readable execution summary
- deterministic process exit code
- chronicle events appended to `var/system/chronicle.jsonl`

---

## Resolution Model

1. Collect changed paths.
1. Normalize paths relative to repo root.
1. Match each path against ordered claim globs compiled from [`system/pivots.toml`](pivots.toml).
1. Fail immediately if any governed path resolves to zero or multiple claims.
1. Union proof sets and projection sets for the resolved claims.
1. Keep only items whose `earliest_stage` is less than or equal to the current stage.
1. Prefer changed-only execution when the proof set declares support for it.
1. Emit the exact command plan before execution.

---

## Stage Semantics

- `scaffold`: construction only; no freehand incomplete skeletons.
- `edit`: local schema and shape guidance; safe autofix allowed.
- `commit`: deterministic changed-scope blocking checks.
- `push`: fast cross-surface and type-level integration checks.
- `ci_fast`: authoritative fast integration lane.
- `ci_full`: repo-wide semantic closure.
- `scheduled`: slow, strict, external, and time-series governance.

---

## Integration Path

### Step 1: Observe

Add `run_universal_gate --stage commit --dry-run` and `--stage push --dry-run` as explicit
commands. Compare emitted plans with current hooks and `just` recipes.

### Step 2: Mirror

Invoke the universal gate in hooks and CI as a non-blocking mirror. Current hooks remain
authoritative while plan mismatches are reported.

### Step 3: Switch

Make the universal gate authoritative for semantic routing:

- [`.githooks/pre-commit`](../.githooks/pre-commit) calls `--stage commit`
- [`.githooks/pre-push`](../.githooks/pre-push) calls `--stage push`
- `just ci-fast` calls `--stage ci_fast`
- `just ci` calls `--stage ci_full`
- agent profiles replace hand-written `pre_commit_commands` with the same entrypoint

### Step 4: Compress

Delete hand-maintained semantic gate lists that have become compiled outputs, including heavy-hook
classification residue and duplicated routing summaries.

### Step 5: Evolve

Use telemetry to identify escaped failures and move them earlier through construction wrappers,
schema guidance, changed-scope proof layers, or all three.

---

## MVP Acceptance

1. All changed paths covered by the MVP claims resolve to exactly one claim.
1. The emitted plan is stable for the same path set and stage.
1. Hook, `just`, and agent entrypoints converge on the same semantic routing logic.
1. Late-detection distance starts being measured, not guessed.
1. Heavy-lane skip logic begins to shrink rather than expand.

---

## First Claim Set

Implement the MVP resolver for these claims first:

1. `openspec-truth`
1. `docos-governance`
1. `repoos-governance`
1. `mcp-assembly`
1. `work-control`
1. `runtime-shells`

This mirrors the highest-value bootstrap set already identified in the active blueprints and gives
the universal gate enough surface area to retire the most expensive routing ambiguity first.
