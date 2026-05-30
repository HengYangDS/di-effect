# Design: CI Evidence Global Batch Order

---

## Context

`var/evidence/ci/remote-pipelines.events.jsonl` remains the retained remote CI fact stream. The
capture command already sorts rows within each provider payload. However, a command invocation can
produce multiple payloads, especially one per requested ref. Appending each payload independently
means file order can still move from a newer `dev` pipeline to an older `master` pipeline.

Because the scanner interprets file order as residual closure order, the command invocation is the
right batch boundary for temporal ordering.

---

## Goals / Non-Goals

**Goals:**

- Order all pipeline blocks from one capture invocation by provider creation time.
- Keep block-local row shape stable.
- Keep bounded JSONL readers as the query mechanism.

**Non-Goals:**

- Do not rewrite historical evidence.
- Do not add global indexes or alternate storage.
- Do not change remote provider API calls beyond when job details are fetched.

---

## Decisions

- Fetch all requested pipeline list or explicit pipeline payloads first.
- Normalize them into pipeline observation rows.
- Sort the collected pipeline rows once by `created_at`, then `pipeline_id`.
- Fetch optional job rows after sorting, so job requests follow the append order.
- Continue sorting job rows inside each pipeline by job timing fields.

---

## Risks / Trade-offs

- Risk: explicit multi-pipeline-id capture now follows provider time rather than CLI argument order.
  Mitigation: retained evidence is a fact stream, and temporal order is the stronger closure
  contract.
- Risk: job API calls start after all pipeline payloads are fetched. Mitigation: this command is
  read-only evidence capture, and the batch size is already bounded by `--per-page`.

---

## Open Questions

- None.
