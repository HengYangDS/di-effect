# Design

## Context

See `proposal.md` — Why. The repository's documentation contract says what a decision record may
hold: the reason for a choice among alternatives, its consequences and the condition for looking at
it again. It is not a status page, and it names the contract that owns current behaviour.

## Goals / Non-Goals

**Goals:**

- The acceptance of phase 1, and the evidence it rests on, live in the repository.
- The phases and their acceptance conditions, which the acceptance and the gate on phase 4 depend on,
  are stated where a later Change can cite them.

**Non-Goals:**

- A status page of every phase. The state of phases 0, 2 and later belongs to their own Changes and
  specifications.
- Moving the lakehouse design into the repository. Only the part this decision needs is carried.
- Rerunning the week or reconstructing its lost report.

## Decisions

### D1 — One record, whose decision is the acceptance

The choice the owner made is between accepting phase 1 on the evidence that survived and running the
week again. That is a decision with alternatives, so it is a record. The phase plan is carried as the
record's context, because without it neither the condition that was met nor the gate it opens can be
read; it is not restated as a decision of its own.

### D2 — The record names its evidence and its gaps, not local paths as authority

The daily reports and the verdict's summary are local records outside the repository. The record
says what they show and what was lost, and it does not point at an ignored path as if it were a
durable carrier.

### D3 — The current owner is the archive lake's specification

Phase 1 delivered the behaviour that `openspec/specs/archive-lake/spec.md` owns. The record names it
as the current owner; the record itself owns no behaviour.

## Risks / Trade-offs

- **The acceptance rests on partial evidence.** The record says so in its own words: the last day's
  runs and the verdict's report are not recoverable. That is the trade the owner chose over a second
  week.
