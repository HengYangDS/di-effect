# Design: agent-harness-surface-map

---

## Context

The repository already has strong agent surfaces: Tao, agent rules, active directives, OpenSpec,
skills, MCP, control-plane runtime, task worktrees, proof lanes, Chronicle, and stable manifests.
The failure mode is not absence of process. The failure mode is local interpretation: one agent can
look at only completion claims, only prompt workflow, only OpenSpec, or only MCP and call that the
whole harness.

This change introduces a bounded map rather than a new harness runtime.

---

## Goals / Non-Goals

**Goals:**

- Classify agent harness surfaces by Tao layer and evidence axis.
- Preserve the distinction between normative authority, runtime state, evidentiary truth, and
  projection surfaces.
- Record external OpenSpec, Spec Kit, Superpowers, and MCP patterns as evidence rather than
  authority.
- Make future harness analysis harder to narrow into one local execution slice.

**Non-Goals:**

- Add a new CLI doctor or validation command.
- Add a new skill family, MCP profile, or host plugin.
- Make `docs/studies` normative.
- Replace existing OpenSpec or skill activation governance.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate --all`
  - `di-effect repo openspec official archive <change> --yes`

- Repo-local extensions retained:

  - `docs/_meta/agent_harness_surface_map.json` as descriptive machine-readable metadata.
  - `docs/studies/dossiers/agent-harness-surface-map.md` as non-normative research.
  - `agent-surface-contracts` as the existing owner for backend-neutral agent entrypoints, shared
    skills, and machine-readable manifests.

- Rejected parallel workflow:

  - A new "harness" capability or runtime is rejected because the invariant is classification of
    existing agent surfaces, not a new lifecycle authority.

---

## Decisions

- Extend `agent-surface-contracts` instead of creating a new capability. The owner object already
  includes agent entrypoints, shared skills, and machine-readable manifests.
- Keep JSON descriptive and explicit rather than generated. The first useful artifact is a stable
  schema and vocabulary; generation can follow only after consumers prove the shape.
- Keep external references in research and metadata. External workflow projects provide evidence
  that harness is broader than execution, but their phase gates do not override this repository.
- Treat completion claims as one harness projection. They remain useful but explicitly incomplete
  without the larger surface map.
- Make conversation coverage explicit. The dossier carries a coverage ledger and destructive option
  set so future closeout cannot silently compress the broad harness question back into one local
  implementation slice.

---

## Risks / Trade-offs

- Risk: A map can drift from source surfaces. Mitigation: record canonical paths and validate JSON
  parse, OpenSpec, and docs governance in this slice; consider a future harness doctor.
- Risk: Research prose can be mistaken for normative truth. Mitigation: the dossier states
  non-normative status and promotes only one OpenSpec requirement.
- Risk: The map can look like a new ontology. Mitigation: the schema is anchored on Tao layers and
  `must_not_own` boundaries.

---

## Migration Plan

- Add the JSON map and research dossier.
- Update research indexes and doc registry.
- Add delta requirements to `agent-surface-contracts`.
- Validate docs, JSON, OpenSpec, and skill activation.
- Archive the OpenSpec change after implementation.

---

## Open Questions

- Should a future harness doctor live under `di-effect control-plane check` or
  `di-effect repo check`?
- Should completion claims become Chronicle-bound in the next slice?
