# Design: Quality CI Conflict Proof

---

## Context

The skill portfolio already separates local quality-gate triage from CI runtime parity diagnosis.
Existing proof covers CI-only drift, local-gate boundaries, and multi-skill composition, but only
one portfolio conflict case exists. The remaining risk is a mixed signal where a remote CI failure
looks like parity drift even though the same gate failure reproduces locally.

---

## Goals / Non-Goals

**Goals:**

- Prove that identical local and remote gate failures stay owned by `di-effect-quality-gate-triage`.
- Keep `di-effect-ci-runtime-parity-diagnosis` reserved for runner, emulator, interpreter, checkout,
  cache, artifact, or hosted-only drift.
- Extend the existing proof ledger and live capability spec without adding a parallel mechanism.

**Non-Goals:**

- Do not change the activation contract relation graph.
- Do not add a new meta skill or split either existing skill.
- Do not change CI runtime behavior or policy gate command behavior.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change proposal, delta spec, task checklist, validation, and archive lifecycle.

- Repo-local extensions retained:

  - `.config/tooling/repo/skill_proofs.yaml` remains the single proof ledger.
  - `.config/tooling/repo/skill_activation_contracts.toml` remains the relation and ownership SSOT.

- Rejected parallel workflow:

  - A per-skill eval file or secondary relation registry would duplicate the existing proof and
    activation contract authorities.

---

## Decisions

- Add one conflict-resolution proof case under the `di-effect-quality-gate-triage` suite because
  quality-gate triage is the selected primary owner when the hosted failure reproduces locally.
- Keep `di-effect-ci-runtime-parity-diagnosis` as a forbidden skill in this case to make the
  conflict decision explicit instead of treating the CI signal as supporting parity evidence.
- Update `agent-surface-contracts` only with the durable invariant; proof report artifacts remain
  generated evidence.

---

## Risks / Trade-offs

- Risk: The new case could over-forbid CI runtime parity for real hosted drift. Mitigation: The
  prompt requires identical local reproduction and absence of runner, cache, artifact, interpreter,
  or checkout drift before forbidding parity diagnosis.

---

## Migration Plan

- Add the proof case and regenerate the proof report.
- Validate skill proof, skill scan, activation contract, OpenSpec, docs, and changed-scope policy.
- Archive the OpenSpec change after all tasks are complete.

---

## Open Questions

- None.
