# Design: Declare the Decision Index Line Ceiling for This Repository

## Context

ETHOS 0.3.0-beta.1 checks that a directory README stays within the paradigm parameter
`size.index_nonblank_lines` (default 100, bound 500). The repository may declare its own
value in `.ethos/rules.toml` under `[paradigm.size]`; a higher value within the bound applies
when `[paradigm.size.reasons]` states why. The decisions index carries one row per decision
record and reached 100 nonblank lines at DR-0085; at DR-0086 it was held at 99 by trimming
wrapped lines. The docs registry requires the index to route to every record, so the count
grows by one row per record.

## Goals / Non-Goals

**Goals.** Keep the decision index complete within the docs health check by declaring this
repository's own `size.index_nonblank_lines` value with a reason.

**Non-Goals.** Changing any other paradigm parameter, any rule, requirement, package or
behaviour.

## Decisions

- Declare `index_nonblank_lines = 200`, within the 500 bound, with the reason that the index
  lists one row per decision record and grows with every accepted record. This is the
  repository's own binding that ETHOS provides; no other parameter is declared.
- Keep the rest of `.ethos` unchanged. The file carries only the `[paradigm.size]` table and
  its reasons.

## Risks / Trade-offs

- The raised ceiling lets the index grow to 200 nonblank lines before the next review; the
  index stays a navigation page of table rows, and a further raise would need a new reason.
- If a later ETHOS release changes the binding format, the declaration is reported as a gap
  and the default stays in force; it never loosens a parameter silently.
