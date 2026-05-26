# Design: Chronicle Payload Compaction

---

## Decision

Keep JSONL as the Chronicle write-side fact stream and bound high-cardinality reference carriers at
the Chronicle envelope and loading boundaries.

The observed problem is not many rows. It is oversized rows caused by path-list carriers that are
useful for provenance but too expensive to inline repeatedly. A database or faster JSON parser would
not remove that payload from disk, prompts, or archived rows. The minimal repair is to make the
existing compaction rule apply to the nested carriers that transition payloads use.

---

## Shape

- Use one canonical row compaction helper for read-time loading and physical compaction.
- Apply the same helper to transition payload reference fields before storing the payload inside a
  Chronicle row.
- Keep previews stable and count metadata explicit:

  - `<field>` keeps the bounded preview.
  - `<count_field>` records the original number of string refs.
  - `<truncated_field>` records that truncation happened.
  - `<preview_limit_field>` records the configured preview limit.

---

## Alternatives Rejected

- Required `orjson`: rejected because the current evidence points to oversized payload IO and prompt
  exposure, not JSON decode CPU. Faster parsing remains optional through canonical JSON helpers when
  separately justified.
- SQLite or DuckDB Chronicle store: rejected for this batch because random access and joins have not
  been proven as stable requirements. Derived indexes can be added by a separate approved change
  without moving Chronicle truth out of JSONL.
- Rewriting ignored local evidence in the tracked patch: rejected because ignored runtime files are
  local evidence, not repository source. The mechanism should make future rows bounded and let
  operators run explicit compaction when they want to reclaim local storage.
