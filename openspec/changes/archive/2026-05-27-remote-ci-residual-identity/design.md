# Design: Remote CI Residual Identity

---

## Context

`var/evidence/ci/remote-pipelines.events.jsonl` multiplexes GitLab/GitHub pipeline and job
observations across refs, SHAs, pipelines, and jobs. Treating file order as the only closure signal
collapses unrelated facts into one residual slot. That violates the evidence loop: Chronicle and
evidence streams may be append-only, but interpretation must preserve the subject identity being
judged.

---

## Goals / Non-Goals

**Goals:**

- Keep remote CI residual discovery bounded and JSONL-backed.
- Prevent unrelated clean CI rows from closing a runtime residual.
- Preserve same-pipeline/job/run or same SHA/ref recovery closure.
- Preserve scheduler closure for matching same-ref scheduler recovery evidence.

**Non-Goals:**

- Do not introduce a secondary datastore, index, or parser API.
- Do not make provider API calls from skill opportunity scanning.
- Do not split CI scheduler evidence into a new skill.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate`
  - `di-effect repo openspec official archive`

- Repo-local extensions retained:

  - Remote CI evidence capture remains a repo-owned command-plane surface.
  - Skill opportunity scanning remains the repo-local evidence-to-skill projection.

- Rejected parallel workflow:

  - A database or indexed projection is unnecessary for this defect because the parser already reads
    bounded JSONL rows; the missing piece is identity-aware interpretation.

---

## Decisions

- Store the active residual as a private in-memory object containing kind, detail, and source
  payload while scanning bounded rows.
- Close an active residual only when the recovery observation matches by provider plus job,
  pipeline, run, workflow run, or SHA/ref identity.
- Allow scheduler residuals to close on provider/ref matches so retained same-ref scheduler recovery
  evidence still silences stale provider incidents.
- Keep the public parser return type unchanged: one compact detail string or `None`.

---

## Risks / Trade-offs

- Risk: A runtime residual without stable identity can remain visible longer. Mitigation: Remote CI
  capture already preserves pipeline/job/ref/SHA fields when available; a remaining row is safer
  than a false negative.
- Risk: Multiple simultaneous residuals are still compacted to one current detail. Mitigation: This
  keeps the current report shape stable; multi-residual projection can be a separate evidence-backed
  change if repeated incidents require it.

---

## Migration Plan

- Update parser identity matching.
- Add focused regression tests.
- Run skill scan/proof and changed-scope policy.

---

## Open Questions

- None.
