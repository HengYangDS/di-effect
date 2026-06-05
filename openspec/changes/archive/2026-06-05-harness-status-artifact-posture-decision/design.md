# Design: harness-status-artifact-posture-decision

---

## Context

The status report is a projection over `docs/_meta/agent_harness_surface_map.json` plus repository
path facts. A tracked generated copy would be convenient for reading, but it would also introduce a
second place where harness status appears authoritative.

Under the Tao chain, the map is the bounded machine manifest, OpenSpec owns the normative transition
contract, and the command output is an inscription-time projection. Persisting the projection as a
canonical DocOS artifact would blur those layers unless a separate change defines source ownership
and freshness proof.

## Decision

- Keep `di-effect repo check governance agent-harness-status` as an on-demand read-only command
  projection.
- Mark `status-report-artifact-posture` as decided with OpenSpec proof.
- Add `decided_maintenance_question_count` so the status report makes the closed decision queue
  visible instead of only showing unresolved and deferred work.

## Boundary

- This change does not add a tracked generated status report.
- This change does not prevent future tracked artifact promotion; it requires a separate OpenSpec
  change with source ownership and freshness proof.
- This change does not alter residue status semantics.
- This change does not generate the harness map from another source.
