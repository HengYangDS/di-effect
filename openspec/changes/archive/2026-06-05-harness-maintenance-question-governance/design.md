# Design: harness-maintenance-question-governance

## Decision

Maintenance questions remain a read-only design-debt queue inside
`docs/_meta/agent_harness_surface_map.json`. The queue is governed by local validation:

- `owner_surface` must reference a declared surface family.
- `opened_date` must use `YYYY-MM-DD` and must not be after the map `last_updated` date.
- `status` must be one of `unresolved`, `deferred`, or `decided`.
- `review_cadence` must be one of `on-trigger`, `on-contract-change`, or `on-closeout-claim`.

The derived status report exposes both the total maintenance question count and the unresolved
question count. It also projects the queue metadata. Report status remains controlled only by
validation issues and open residue, so unresolved questions do not masquerade as incomplete
implementation work.

## Rationale

The harness discussion has two different kinds of unfinished work:

- residue: implementation or governance work that must close before a claim is complete;
- maintenance questions: explicit future judgment points that may remain open without invalidating
  the completed claim.

Treating both as residue would erase the distinction. Leaving maintenance questions as prose would
hide design debt. A small machine-readable queue keeps the distinction auditable.

## Alternatives Rejected

- **Due dates or time-based scheduling**: this would invent operational state outside the harness
  map. Event-based cadence is enough for the current governance layer.
- **Promoting unresolved questions to `open_residue`**: this would make a closed harness impossible
  whenever a future design question is intentionally retained.
- **Free-form owner labels**: ownership must bind back to the existing surface families, otherwise
  the queue would become another authority map.
