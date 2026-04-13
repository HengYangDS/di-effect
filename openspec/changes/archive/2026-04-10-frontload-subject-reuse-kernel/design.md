# Design: Frontload Subject Reuse Kernel

______________________________________________________________________

## Context

The repository was already converging on a smaller semantic kernel: stable `subject=` for what is
changing, explicit `reuse=` for how the abstraction should move, and chronicle/reflection surfaces
for feedback after execution. The missing piece was not another governance subsystem. The missing
piece was that the same kernel was not yet recorded consistently across authoring, validation, and
reflection.

This change formalizes that the proposal phase must decide `subject` and `reuse` first, that
`reuse=extract` is a topology move requiring design evidence, and that the existing governance
reflection report is the place where those active decisions remain visible after execution.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Reuse one minimal planning kernel across authoring, validation, and reflection.
- Keep official OpenSpec lifecycle semantics primary.
- Frontload extract-topology decisions so they cannot slip through as implementation residue.
- Keep the feedback loop inside existing governed output surfaces.

**Non-Goals:**

- Create a new meta-thinking service, database, or workflow runtime.
- Add a second ownership registry beside live capability specs.
- Auto-refactor packages or auto-archive changes from reflection output.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug>`
  - `openspec validate`
  - `openspec archive <slug>`

- Repo-local extensions retained:

  - schema templates and instructions that frontload `subject=` / `reuse=`
  - completeness and change-surface gates for `reuse=extract` design requirements
  - shared skill guidance and machine prompt defaults for propose preflight
  - governance reflection projection of active routing signals

- Rejected parallel workflow:

  - a separate meta-governance subsystem or planning OS because the same semantic kernel already
    fits inside OpenSpec authoring plus existing repo-local validation and reflection surfaces

______________________________________________________________________

## Decisions

- DECISION: keep `subject + reuse` as the minimal planning kernel. RATIONALE: `subject` answers
  what semantic object is changing; `reuse` answers whether the repository should reuse, extend,
  extract, or create an owner. Together they frontload both ownership and compaction intent.
- DECISION: keep official OpenSpec CLI semantics primary and extend them through tracked schema,
  skills, and validators only. RATIONALE: this preserves one lifecycle authority and avoids a
  second workflow dialect.
- DECISION: treat `reuse=extract` as a topology move that requires `design.md`. RATIONALE: extract
  decisions are exactly where duplicate implementations and owner drift get smuggled in unless the
  current owner-absorption argument is made explicit.
- DECISION: project active routing kernel signals through the existing governance reflection
  report. RATIONALE: the feedback loop should reuse the current report plane instead of inventing a
  second meta report.
- DECISION: retire residue through compaction, not compatibility shells. RATIONALE: when a change
  chooses `extract` or `new`, the design must name which duplicate or residual surfaces will be
  consolidated or removed rather than allowing long-lived overlap.

______________________________________________________________________

## Risks / Trade-offs

- RISK: stricter completeness will fail loosely scoped extract changes. MITIGATION: shared propose
  guidance and schema templates now frontload the decision before implementation starts.
- RISK: one change touches several live capabilities. MITIGATION: the proposal separates them with
  distinct subjects and keeps one subject per owner.
- RISK: reflection output grows. MITIGATION: the new data is projected into the existing governed
  report structure instead of adding another reporting surface.

______________________________________________________________________

## Migration Plan

- Record the routing kernel explicitly in this change proposal and delta specs.
- Keep shared propose/workflow entrypoints aligned with the same preflight.
- Keep completeness and surface aggregates enforcing `design.md` for `reuse=extract`.
- Use governance reflection output as the current review surface for active subject/reuse drift.
- Later archive this change into live specs once broader convergence work is ready to fold in.

______________________________________________________________________

## Open Questions

- Should a later change require structured no-reuse rationale for `reuse=new` in addition to the
  current new-capability evidence?
- Should governance reflection eventually project unresolved residue-retirement items as a separate
  compaction backlog, or is the existing report sufficient?
