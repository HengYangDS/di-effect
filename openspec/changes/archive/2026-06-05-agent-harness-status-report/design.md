# Design: agent-harness-status-report

---

## Boundary

The status report is a projection, not a lifecycle authority. It reads the harness map, reuses the
existing map validation checker, and renders the current state. It does not write files, update the
map, inspect external networks, or judge work beyond the residue statuses already in the map.

---

## Report Shape

The JSON report contains:

- `schema_version`
- `source_map_ref`
- `status`: `invalid`, `closed`, or `open_residue`
- `authority`
- `summary`
- `surface_families`
- `residue_status`
- `open_residue`
- `validation_issues`

The human report is intentionally short: status, surface count, residue counts, validation result,
and open residue next actions.

---

## Status Semantics

The report status is:

- `invalid` when the map cannot be loaded or the existing governance checker reports issues;
- `open_residue` when the map is valid and at least one residue row is open;
- `closed` when the map is valid and no residue row is open.

`open_residue` is not a command failure. The command fails only for `invalid`, because an invalid
map cannot support a trustworthy status projection.

---

## Non-Goals

- Do not generate tracked report artifacts in this slice.
- Do not close the external vocabulary drift guard.
- Do not introduce a harness score.
- Do not let the status report override Tao, OpenSpec, skills, MCP, control-plane, proof, or
  Chronicle ownership boundaries.
