# Design: harness-external-evidence-dates

---

## Boundary

External projects remain evidence. The map must not fetch or validate remote content during local
policy checks because that would make repository governance depend on network availability and
external uptime.

---

## Date Semantics

`observed_date` records when this repository last inspected the external reference for the purpose
of harness comparison. It is not a freshness guarantee and does not imply that the upstream project
is stable. Review triggers still decide when another observation is needed.

The doctor validates shape only:

- the field must exist;
- it must use `YYYY-MM-DD`;
- it stays attached to external reference rows rather than the whole map.

---

## Non-Goals

- Do not add remote URL fetching to `di-effect repo check governance agent-harness`.
- Do not make the external references normative.
- Do not generate the harness map from the dossier in this slice.
