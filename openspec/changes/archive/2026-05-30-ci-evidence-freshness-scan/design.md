# Design: CI Evidence Freshness Scan

---

## Context

The remote CI evidence lane intentionally uses append-only JSONL because hosted pipeline/job
observations are facts, not authoritative repo configuration. The current parser already reads the
file through bounded JSONL helpers and can identify unresolved scheduler/runtime residuals.
Freshness is a different question: does the retained fact stream include successful hosted CI
observations for the current public branch SHAs?

The answer can be derived locally by comparing `git rev-parse dev`, `git rev-parse master`, and the
bounded retained CI rows. There is no need for `skill-scan` to call GitLab, and no need for an index
while the current evidence reader remains bounded.

---

## Goals / Non-Goals

**Goals:**

- Surface stale or missing retained hosted CI success evidence for current public refs.
- Reuse `di-effect-ci-runtime-parity-diagnosis` and `ci_runtime_residual_evidence`.
- Close the residual only when a retained pipeline observation succeeds for the same ref/SHA.
- Keep `skill-scan` local, read-only, and bounded.

**Non-Goals:**

- Do not replace the CI evidence JSONL stream.
- Do not introduce orjson, SQLite, Parquet, or a projection without measured query pressure.
- Do not fetch remote provider state during opportunity scanning.
- Do not require CI evidence files to exist in fresh local or hosted checkouts.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate`
  - `di-effect repo openspec official archive`

- Repo-local extensions retained:

  - `di-effect ci evidence gitlab-pipelines` remains the provider-facing capture command.
  - `di-effect repo opportunity skill-scan` remains the local evidence-to-skill projection.
  - `var/evidence/ci/remote-pipelines.events.jsonl` remains the retained fact stream.

- Rejected parallel workflow:

  - A provider-backed scanner would make reports depend on network and credentials.
  - A new datastore would solve a query problem that has not been measured for this evidence lane.

---

## Decisions

- Resolve only the repo's public publication refs: `dev` and `master`.
- Run freshness comparison only when the retained remote CI evidence file is present.
- Match pipeline success evidence by ref plus SHA, accepting full or compatible short SHAs.
- Ignore job rows for public ref freshness; job rows support diagnostics, but pipeline rows prove
  branch-level hosted CI status.
- Reuse the existing CI runtime residual issue so task projection and convergence remain MECE.

---

## Risks / Trade-offs

- Risk: A local stale evidence file can report a residual even when GitLab is already green.
  Mitigation: the report's next gate points to the repo-owned capture command that records closure.
- Risk: Fresh clones stay silent because no retained evidence file exists. Mitigation: publication
  closeout still requires explicit GitLab observation; this scanner rule only prevents stale local
  evidence from looking closed.
- Risk: Public branch names are fixed to `dev` and `master`. Mitigation: those names are already the
  repository publication contract for this batch.

---

## Migration Plan

- Add a public git ref SHA helper.
- Extend remote CI evidence parsing with current-public-ref success gap detection.
- Route the freshness detail through existing skill evidence rows.
- Add focused regression tests and update OpenSpec/proof command text.
- Run focused tests, skill scan/proof, OpenSpec checks, policy, archive, closeout, and hosted CI
  observation.

---

## Open Questions

- None.
