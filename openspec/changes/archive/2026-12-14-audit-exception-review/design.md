# Design

## Context

See `proposal.md` — Why. What shapes the approach:

- `noxfile.judge_exceptions` fails an exception when `exception["review"] < today`, and the `audit`
  session reports every record it applied. The policy's own header states that a fixed release
  published before the advisory database is updated still reads as unpatched, and that the review
  date is what bounds that gap.
- The exception has been in the policy since 2026-11-15 with a review date of 2026-12-15.

## Goals / Non-Goals

**Goals:**

- The one exception carries a review date in the future, with the advisory re-read and that reading
  recorded where a reader can find it.
- `audit` and the full proof stop failing on an expired date.

**Non-Goals:**

- Changing the reason, the package, the ids or the source of the exception.
- Removing the exception, or adding another record.

## Decisions

### D1 — Only `review` moves

`recorded` states when this acceptance was written. The acceptance itself has not changed, and moving
`recorded` would claim an analysis of the lock that did not happen. The basis for the renewal is D2
and this Change's archive, which is where a reader looks when asking why a date moved.

### D2 — The advisory was read again, and that reading is the basis

Read on 2026-12-14 through the advisory database's API. The entry `PYSEC-2021-876` still names the PyPI package
`apache-dolphinscheduler`; its affected range still introduces at `0` with no `fixed` event; its
listed versions still reach the 4.x line, so no release is outside it; and the entry was last modified
on 2025-10-09. Nothing in the exposure changed since the record was written, so the reason the record
states — the advisory describes the server API's defect, while the PyPI distribution is the SDK first
published after that fix — stands on the same evidence it did before.

### D3 — One period, not an open date

The new date is 2027-01-15, one month after the expired one. A longer period leaves the same question
unanswered for longer, and answering it costs one read of the advisory and one line here.

## Risks / Trade-offs

- **A renewal can conceal that the exposure is permanent.** It does not: the new date passes in a
  month in turn, and the record stays in the policy with its reason. What the renewal buys is that
  `audit` keeps failing on what changes rather than on a calendar.
- **The alternative is to remove the exception**, which makes `audit` report a finding on every run
  that the repository does not act on, and leaves no record of why it is accepted. The record plus a
  review date is the honest form; the date is what keeps it honest.
