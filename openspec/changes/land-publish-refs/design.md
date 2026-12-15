# Design: Name Both Publication Refs

## Context

- The step the previous Change added says readiness "names the refs that root can publish", then
  that "the main checkout's names `dev` and `main`".
- Readiness admits one target ref. In the lane it is the proposal branch; in the main checkout it is
  `dev`. Its `next.argv` is therefore one `--ref`, and a second ref is published only because the
  caller writes it.
- The closeout moves `main` with the accepted branch when `.ethos/release.toml` declares
  `[release] mirror = "accepted_ff"`, so `main` does need publishing beside `dev`.

## Goals / Non-Goals

Goal: the step matches what the tool prints, so a reader who copies `next.argv` and adds nothing
still publishes both refs the closeout prepared.

Non-goals: the release and tag path, a wrapper script, and any change to ETHOS.

## Decisions

**D1. State the source of each ref.** The step names the one ref readiness prints — the lane's
proposal branch, or the main checkout's `dev` — and says that `main` is named beside it because the
closeout moved it. The command block already carries both refs, so the prose and the block agree.

## Risks / Trade-offs

- The product may later name both refs in readiness. The step then reads as one ref too few, not as
  a wrong command: the block remains the command to run.

## Verification

- A readiness run in the main checkout after a closeout prints a single `--ref`, and the publication
  with `main` named beside it is accepted.
- Prettier and markdownlint accept the edited files at the declared 100 columns.
