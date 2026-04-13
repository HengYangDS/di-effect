# Design: Rules Fast-Lane Governance Hardening

______________________________________________________________________

## Context

This work tightens repository-local governance surfaces that already existed but were not fully
hard-enforced. The affected areas cross repo policy, docs fast lanes, workflow summary artifacts,
handoff contracts, and Windows-local proof stability, so the change needs one explicit design note
instead of relying on scattered implementation rationale.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- turn soft or noisy governance surfaces into deterministic fast-lane proof contracts
- keep official OpenSpec change lifecycle semantics intact while recording this repo-local hardening
- preserve existing policy ownership instead of inventing a second capability for related proof work

**Non-Goals:**

- redesign the surrounding runtime, delivery, or product behavior
- add a parallel workflow or waiver layer for docs, policy, or handoff validation
- weaken policy scope just to avoid Windows-local fixture constraints

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec instructions <artifact>`
  - `openspec/specs/proof-lane-execution/spec.md`

- Repo-local extensions retained:

  - `scripts.run.run_policy --mode fast --changed-only`
  - `scripts.run.run_doc_checks_fast`
  - repo-local contract checkers and policy loaders under `di_effect_tooling.repo`

- Rejected parallel workflow:

  - ad hoc doc or governance exceptions, because they would hide drift instead of proving the
    canonical repo-local surfaces

______________________________________________________________________

## Decisions

- Keep the change routed to `proof-lane-execution` because the stable invariant is proof-lane
  behavior, not a new domain capability.
- Tighten workflow and handoff artifacts at the generator/checker contract level by requiring
  actionable `evidence_refs` and `next_steps`.
- Add dedicated structural proofs for repo-root layout and agent-guide contracts instead of leaving
  those rules as narrative guidance.
- Stabilize Windows-local config-layout allowlist tests by using shorter fixture roots rather than
  weakening allowed-file exemptions.
- Fix doc fast-lane failures by regenerating canonical outputs and normalizing markdown structure
  instead of suppressing the doc checks.

______________________________________________________________________

## Risks / Trade-offs

- Risk: stricter artifact schemas can invalidate older generated workflow or handoff outputs.
  Mitigation: generators now emit the stricter fields and empty-state contracts include explicit
  next-step guidance.
- Risk: generated docs surfaces can create noisy diffs during governance work.
  Mitigation: keep doc registry and auto-block surfaces synchronized as part of the same proof lane.
- Risk: a single capability delta can become too broad.
  Mitigation: keep the scope limited to fast-lane proof behavior and record secondary impacts only
  in proposal/design sections.

______________________________________________________________________

## Migration Plan

- regenerate workflow or handoff artifacts after contract changes land
- resync generated doc registry and auto-block surfaces before running fast doc or policy lanes
- archive this change only after the hardened proofs are merged and promoted

______________________________________________________________________

## Open Questions

- None at this stage; remaining follow-up is operational closeout after merge.
