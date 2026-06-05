# Design: Harness TDD Feedback Contract

---

## Context

The current harness map has strong closeout machinery: required surface families, external reference
boundaries, maintenance posture, residue status, and a derived status report. The missing primitive
is the feedback loop that should happen before implementation when a harness behavior changes.

The change must preserve the existing owner model. Tao remains judgment source text, OpenSpec
remains transition authority, proof lanes remain evidentiary closure, and the harness map remains a
machine-readable projection.

---

## Goals / Non-Goals

**Goals:**

- Encode test-first feedback as a required harness map row.
- Make the doctor fail when the feedback loop is missing or underspecified.
- Show feedback-loop posture in the read-only status report.
- Bind the new row to repository proof refs instead of prose-only claims.

**Non-Goals:**

- Introduce a new lifecycle authority or parallel TDD workflow.
- Treat external projects such as Spec Kit or Superpowers as normative repo process.
- Force test-first mechanics onto metadata-only corrections that do not alter behavior.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/proposal.md`, `design.md`, `tasks.md`, and delta specs.
  - `openspec/specs/agent-surface-contracts/spec.md` as the live capability owner.

- Repo-local extensions retained:

  - The agent harness doctor validates repository-specific map row content.
  - The derived status report remains a read-only command projection over the map.

- Rejected parallel workflow:

  - A new `tdd-harness` capability or command would split authority. The feedback loop is part of
    the existing agent surface contract and proof-lane evidence posture.

---

## Decisions

- Add `feedback_loops` to the existing harness map instead of embedding TDD in prose. The row is
  machine-checkable and can be projected by status tooling.
- Require `intent`, `failure_signal`, `implementation_response`, and `refactor_signal` fields. These
  fields distinguish test-first semantics from generic proof existence.
- Require bounded repository `proof_refs`. This prevents a feedback-loop claim from becoming an
  unverified checklist item.
- Keep status reports derived. They expose feedback-loop count and rows but do not create new
  authority.

---

## Risks / Trade-offs

- Risk: TDD could be over-applied to mechanical docs-only edits. Mitigation: The row targets
  behavior-changing harness work rather than every text correction.
- Risk: Feedback-loop fields could drift into ceremony. Mitigation: The doctor checks only stable
  fields and repository refs, not a long process template.

---

## Migration Plan

- Add failing tests for missing feedback-loop validation and status projection.
- Implement row-content validation and status projection.
- Update the live harness map, dossier, and OpenSpec contract.
- Run focused tests, OpenSpec validation, docs checks, policy checks, and closeout.

---

## Open Questions

- None for this slice.
