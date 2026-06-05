# Design: agent-harness-residue-status

---

## Boundary

This change closes a consistency gap in an existing projection. The harness map remains descriptive
metadata, and the governance check remains read-only. No new harness runtime, lifecycle authority,
or provider integration is introduced.

The new object is a residue ledger inside the existing map, not a second source of truth. It records
how the map's coverage findings are classified on 2026-06-05.

---

## Residue Model

Each residue row has:

- `id`: stable row id.
- `status`: one of `accepted`, `closed`, `open`, or `rejected`.
- `owner_surface`: a surface id already declared in `surface_families`.
- `source_finding_ids`: coverage findings represented by the residue row.
- `summary`: bounded human-readable meaning.

Closed rows additionally require `proof_refs`. Open rows require `next_action`. Rejected rows
require `rationale`.

Proof refs are repository refs, not embedded proof logs. The doctor resolves the path portion of
each ref and allows anchors after `#`.

---

## Checker Semantics

The existing `agent-harness` governance check will validate:

- schema version;
- residue rows are present and have unique ids;
- residue statuses are legal;
- owner surfaces exist in `surface_families`;
- every coverage finding id appears in at least one residue row;
- every residue `source_finding_ids` entry names an existing coverage finding;
- closed rows have existing non-runtime proof refs;
- open rows have a next action;
- rejected rows have a rationale.

This moves the map from "well-shaped" to "claim-bound enough to avoid stale closeout prose."

---

## Non-Goals

- Do not generate a rendered harness status report.
- Do not make residue rows normative requirements.
- Do not perform network checks for external references.
- Do not inspect or mutate runtime Chronicle state.
