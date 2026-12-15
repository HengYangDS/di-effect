# Design: Record the Delivery Order

## Context

- The repository's procedure for a delivery is split in two: "Propose and land a change" runs to the
  nomination, and "Close a work lane" begins at the retirement. The publication, and the survival of
  the proof across retirement, have no owner.
- `AGENTS.md` sends a reader to `ethos status --json` for the next command. That answers for the
  root it runs in and cannot say which root a delivery needs next.
- The four steps this Change records were each learned by failing them in the round before it;
  the retrospective of 2026-12-16 records each with its cost.

## Goals / Non-Goals

Goal: a reader who has never delivered in this repository can run the operations in order,
knows which root each belongs to, and knows what a refusal at each step means.

Non-goals: a script, a new check, host admission (the owner's rules, not this repository's), the
forge's interface, and the release and tag path.

## Decisions

**D1. The publication is the last step of "Propose and land a change".** Landing and publishing are
one delivery: the publication's receipt binds the accepted head, and the refs it can name exist only
after closeout. A section of its own would restate the closeout that the preceding steps already
perform.

**D2. `--ref` comes from the root the publication runs from.** Each root's readiness names the refs
that root can publish. The lane's names the proposal branch, because that is what a lane publishes;
the main checkout's names `dev` and `main`. The step says to read readiness in the main checkout and
to take the refs from its own `next.argv`.

**D3. The proof log is copied before the worktree is retired.** `lane retire` removes the worktree
and everything ignored inside it, and a proof writes to the lane's `build/evidence/ethos/`. The copy
is the first step of "Close a work lane", ahead of the retirement preview, so that a retirement
which succeeds cannot take the log with it.

**D4. No script.** The operations are ETHOS's and the forge CLI's own. A wrapper would be a second
owner of their order, and its failure branch would be invisible to whoever reads the repository. The
step names the commands and says that the publication's exit decides whether anything is waited for.

**D5. Name the failure beside its step.** A procedure that says only what to run leaves the reader
to discover what a refusal means. Each new step carries the one refusal it can produce, in the same
place.

## Risks / Trade-offs

- Prose can drift from a CLI flag. Each command is the installed CLI's own form and the step is
  short, so a drift shows at the first run rather than silently.
- The document names a command that `ethos status --json` also names. That is deliberate: status
  answers for the root it runs in, and a delivery moves between two roots.

## Verification

- Every command in the new step matches the flag list of the installed ETHOS, read from
  `ethos land --help` and `ethos publish --help`.
- Prettier and markdownlint accept the edited files at the declared 100 columns.
