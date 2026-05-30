# Design: CI Evidence Temporal Order

---

## Context

`var/evidence/ci/remote-pipelines.events.jsonl` is retained evidence for hosted CI facts. The
scanner reads bounded JSONL rows and uses row order to decide whether a subsequent matching clean
observation closes an earlier residual. GitLab list endpoints return newest pipelines first. When
`--ref dev --ref master --include-jobs` captures multiple pipelines per ref, current successful
pipeline rows can be followed by older pipeline/job rows in the same append batch.

That shape is not a storage-capacity problem yet; the stream is still a known bounded JSONL stream.
The defect is semantic: append order should not make one observation batch look like time ran
backwards.

---

## Goals / Non-Goals

**Goals:**

- Make future GitLab ref-list captures append older pipeline blocks before newer blocks.
- Preserve retried-job closure order inside each pipeline.
- Keep the bounded JSONL evidence stream and current parser helpers.

**Non-Goals:**

- Do not migrate existing evidence rows.
- Do not add an indexed projection without repeated random-access query evidence.
- Do not add parser dependencies for a row-order bug.

---

## Decisions

- Sort normalized pipeline rows within each GitLab API payload by `created_at`, falling back to
  numeric `pipeline_id` for deterministic order.
- Fetch and append job rows through the existing per-pipeline block order, so each block stays
  `pipeline -> jobs`.
- Leave explicit single-pipeline capture behavior schema-compatible; the sort is harmless for a
  one-row payload and deterministic for list payloads.
- Update retained evidence references to describe file-order residual closure in terms of matching
  observations rather than a generic "last parseable row" shortcut.

---

## Risks / Trade-offs

- Risk: provider payloads without `created_at` rely on pipeline id as an approximate order. This is
  still more stable than raw GitLab list order for append semantics and remains deterministic.
- Risk: existing retained rows still contain earlier reverse-ordered batches. Mitigation: the fix
  governs future capture; the current scanner is already clean, and historical rows remain facts.

---

## Open Questions

- None.
