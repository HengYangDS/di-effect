# Proposal: Chronicle Payload Compaction

---

## Why

Chronicle is the judged execution record, but agent-facing consumers should not pay unbounded IO or
context cost to inspect it. Current controls bound top-level `inscription_refs` and `paths`, yet
real local evidence shows legacy transition rows can still exceed 1MB because `payload.files` and
other nested reference carriers preserve thousands of paths.

That is a mechanism gap, not proof that JSONL itself is the wrong write-side stream. The first
principles fix is to keep Chronicle append-only JSONL as the fact stream while bounding
high-cardinality reference carriers at the projection and compaction boundary.

---

## What Changes

In scope:

- Bound transition Chronicle payload reference carriers such as `files`, `paths`,
  `inscription_refs`, `changed_files`, and `final_changed_files`.
- Extend legacy Chronicle loading and explicit physical compaction to compact nested transition
  payload reference carriers as well as top-level reference fields.
- Preserve full counts and truncation metadata beside compacted previews.
- Add focused tests for projection, loading, and physical compaction.

Out of scope:

- Replacing Chronicle JSONL with SQLite, DuckDB, or another query database.
- Adding `orjson` as a required dependency or a second JSON parsing API.
- Rewriting ignored local runtime evidence files as part of the tracked change.
- Creating a new skill or a parallel evidence registry.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `control-plane-coordination`: subject=chronicle-carriers; reuse=extend; change=bound nested
  transition payload reference carriers during projection, loading, and explicit compaction;
  facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/envelopes.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/loading.py`
  - `tests/unit/di_effect_tooling/repo/chronicle/test_envelopes.py`
  - `tests/unit/di_effect_tooling/repo/chronicle/test_loading.py`
  - `tests/unit/di_effect_tooling/repo/chronicle/test_compaction.py`

- Interfaces, migrations, or operational risks:

  - No CLI option changes.
  - Existing ignored Chronicle files are not rewritten by read surfaces.
  - Operators can still use explicit `di-effect control-plane compact` to archive and rewrite local
    Chronicle files when they choose.
