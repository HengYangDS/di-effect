# Proposal: Record the Acceptance of Lakehouse Phase 1

## Why

The lakehouse is built in phases, each accepted by a stated condition, and phase 4 may not start
before phase 1 has a clean week of daily runs. The phases, their conditions and that gate are written
only in the lakehouse design of 2026-12-07, which is kept as local evidence and not in the
repository. The archived design of `archive-lake-export` names the week that accepts phase 1 as work
outside it.

The week ran from 2026-12-09 to 2026-12-15 and its verdict passed, but the verdict's own report and
the week's run directory were deleted afterwards. On 2026-12-15 the owner accepted phase 1 on what
survived and decided not to run the week again. A decision that gates later work, taken on partial
evidence, needs a record that outlives the local evidence it rests on.

## What Changes

- **ADD** `docs/decisions/dr-0053-lakehouse-phase-one-accepted-without-a-rerun.md`: the decision to
  accept phase 1 without a rerun, the evidence it rests on and what was lost, and, as its context,
  the lakehouse's phases with their acceptance conditions and the gate on phase 4.
- Add the record to the index in `docs/decisions/README.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- `docs/decisions/dr-0053-lakehouse-phase-one-accepted-without-a-rerun.md`: new.
- `docs/decisions/README.md`: one row.

No code, specification or test changes.
