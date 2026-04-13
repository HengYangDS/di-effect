# Design: Bind OpenSpec Requirements to Sub-capabilities

______________________________________________________________________

## Context

The repository already has the right live routing registry surface: `openspec/specs/<capability>/design.md` publishes the canonical sub-capability set, active proposals carry `primary invariant=` and capability-level `via=`, and repo-local checks validate registry structure and proposal routes. The missing layer is the live requirement block itself.

Today one capability can legitimately own multiple sub-capabilities, but its `spec.md` requirements do not declare which sub-capability owns which requirement. That leaves current truth one step too coarse for dynamic MECE maintenance. The result is a structural blind spot: proposal routing is precise at change time, while accepted current truth remains less precise after archive.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- bind every live requirement block to exactly one canonical sub-capability;
- require added or modified delta requirement blocks to carry the same ownership metadata;
- reuse the live boundary registry and existing validators instead of adding a second taxonomy source;
- backfill current live specs so the contract is immediately true rather than aspirational.

**Non-Goals:**

- add a new top-level capability or change the current four-capability split;
- replace official OpenSpec archive, validation, or artifact lifecycle semantics;
- solve backend wrapper or AGENTS entrypoint generation in the same change.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/specs/<capability>/spec.md` remains the only live normative truth surface;
  - `openspec/changes/<slug>/specs/<capability>/spec.md` remains the delta surface merged by official archive flow;
  - `openspec validate` remains the baseline lifecycle validator.

- Repo-local extensions retained:

  - live `design.md` boundary docs remain the only checked routing registry for sub-capability names;
  - repo-local spec validators continue to enforce taxonomy and authoring policy on top of official OpenSpec;
  - repository templates add ownership metadata without redefining archive or folder semantics.

- Rejected parallel workflow:

  - a separate requirement-routing registry file was rejected because it would duplicate truth already available from live boundary docs plus the requirement blocks themselves;
  - introducing per-sub-capability spec files was rejected because it would change live capability topology instead of tightening the existing two-level model.

______________________________________________________________________

## Decisions

- Add one explicit metadata line to each live and delta requirement block: `- Sub-capability: <canonical-name>`.
  Rationale: requirement ownership must be visible exactly where current truth lives.
- Treat the metadata as repo-local authoring policy layered on top of official OpenSpec requirement syntax.
  Rationale: this tightens governance without forking lifecycle semantics.
- Validate ownership through the existing live boundary registry.
  Rationale: `design.md` already owns canonical sub-capability names, so the new metadata must resolve there rather than in a second registry.
- Enforce the contract in `check_spec_deltas.py` and shared taxonomy helpers.
  Rationale: existing OpenSpec policy checks already own this boundary and should be extended rather than replaced.
- Backfill all live capability specs in the same change.
  Rationale: partial adoption would leave the current-truth surface inconsistent and undermine the value of the new rule.

______________________________________________________________________

## Risks / Trade-offs

- Authoring burden increases because every requirement now carries one extra metadata line.
  Mitigation: update both live and delta templates and make validation errors specific.
- Existing live specs need a one-time classification pass.
  Mitigation: reuse the current boundary registry and classify each requirement against an already-declared sub-capability.
- Capability-level `via=` in proposal metadata is still coarser than requirement-level ownership.
  Mitigation: keep proposal `via=` as the change-level route while requirement metadata becomes the accepted current-truth route after merge.

______________________________________________________________________

## Migration Plan

- Modify governance and quality delta specs to define the new ownership and validation contract.
- Extend templates and taxonomy helpers to parse requirement ownership metadata.
- Update spec validation to fail missing, stale, or cross-capability ownership labels.
- Backfill live capability specs and README guidance to match the contract.
- Run focused OpenSpec and unit validation, then update task state.

______________________________________________________________________

## Open Questions

- Whether a later change should derive a requirement-to-sub-capability coverage report from live specs for richer routing telemetry.
