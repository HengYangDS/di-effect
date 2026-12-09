# Design

## Context

See `proposal.md` for why and the spec delta for the obligation. The proof declares its gates in
`.ethos/profile.toml`; a gate either names providers or carries a `command` that ETHOS runs and
judges by its exit code (the `lint`, `types` and dependency gates do). Both pipelines run
`mise install --locked` and `mise run bootstrap` before `mise exec --locked -- ethos prove`, so
mise is on the proof's path in each of them, and the environment is synced before the gate runs.

## Goals / Non-Goals

**Goals:**

- The proof fails when the repository's declared environment setup cannot render or complete.

**Non-Goals:**

- Running the setup twice: the gate runs the declared task, not a second `uv sync` of its own.
- Checking the pipelines' other steps, such as `mise install --locked`.

## Decisions

### D1 — Render the declared task rather than run it

The gate runs `mise run --dry-run bootstrap`: mise renders the task from the toolchain and exits
nonzero when it cannot. The task it renders is the pipelines' own, so no second definition of "the
environment setup" exists, and the failure that reached a pipeline is the one this gate refuses.

Running the task itself would also catch a setup that renders but fails. It is left out because the
proof's gates read the environment concurrently: a `uv sync` beside them can rewrite what they read,
and the `behavior` gate already syncs the environment. A setup that renders but fails still fails
the pipelines' first step, which the gate does not replace.

### D2 — A gate of its own, judged by its exit code

The gate carries no providers: nothing measures its output, and the declaration says so. An
environment task's verdict is its exit code, as with the `lint` and `types` gates.

### D3 — The gate is named in the proof policy, and a test keeps every declared gate there

ETHOS runs the full proof over exactly the gates its policy names (`proof.code_correctness_gates`);
a gate declared in the profile but absent from that list is not run at all. The first proof of this
Change passed with sixteen gates and without this one, which is how the omission was found. The
gate is added to the list, and a repository test asserts that the declared gates and the list name
the same set, so a gate added later cannot be skipped without a failing test.

## Risks / Trade-offs

- [The task renders but fails when run] → This gate passes; the pipelines' first step fails. The
  two check different things, and neither replaces the other.
- [mise is not on the proof's path in some environment] → The two pipelines launch the proof through
  `mise exec`; a local run does the same, and a missing mise fails the gate loudly instead of
  passing it.
