# Design: Rebuild a Warehouse Projection From the Lake by a Full Scan

## Context

`warm_back(connection, dataset, target, *, through, snapshot=None, alias="lake")` loads each
exported day up to `through` whose recorded mark differs from the manifest's latest revision,
verifies the holder's read-back stamp and records the mark. A projection rebuild is the same
work over every day the manifest lists, with no boundary the caller could set wrong: the lake is
the authority for the whole history the projection serves.

## Goals / Non-Goals

### Goals

- Rebuild a warehouse projection from every day the lake export manifest lists for the table,
  at the current state or a pinned snapshot.
- Keep the warm-back verification, the mark ledger and the idempotence: a second rebuild skips
  every day.

### Non-Goals

- A DolphinDB client or its load statements; the target is the existing `WarmBackTarget`.
- Measuring the rebuild duration or its gate.
- Removing rows from the projection that the lake no longer lists.
- A guide section: the requirement and the function's docstring carry the rule.

## Decisions

- **The rebuild has no caller boundary.** `rebuild_projection` calls `warm_back` with
  `through=date.max`, so one manifest read selects every listed day; a separate
  `max(partition_day)` read would race an export that lands between the two reads.
- **Nothing listed, nothing rebuilt.** A catalog without the export manifest, or a manifest with
  no row for the table, returns an empty `WarmBack` without calling the target.
- **The result is the warm-back result.** `loaded` and `unchanged` keep the warm-back meaning;
  the per-day verification raises `LakeError` before a wrong mark is recorded.

### Alternatives

- **Requiring the caller to pass `through`.** A caller that passes a stale day silently leaves
  later days unbuilt; the manifest already names the latest day.
- **A separate rebuild ledger.** The target's mark ledger already records what it holds; a
  rebuild is warm-back over all days.

## Risks / Trade-offs

- **A pinned snapshot rebuilds what that snapshot lists.** Days the manifest gained after the
  snapshot are not rebuilt until a rebuild at a later state; that is the meaning of the pin.
- **Rows the lake no longer lists stay.** The rebuild only loads and verifies listed days; it
  does not delete projection rows.
