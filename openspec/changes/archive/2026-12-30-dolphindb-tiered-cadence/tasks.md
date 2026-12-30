# Tasks

## 1. Measurement

- [x] 1.1 Observe two consecutive automatic tiered-storage checks after one policy. Done when
      the watcher output and the server log hold two `check range is` lines for `dfs://coldcad`
      after 2026-12-29 00:00:00 UTC, with the moved partition counts read before and after each
      check, saved in `build/evidence/dolphindb-cold-volume/probe_cadence_results_second_check.json`
      and `server-log-cadence-excerpt.txt`.

## 2. The record

- [x] 2.1 Write DR-0096 in the record form. Done when the DR-0096 file carries decision id
      DR-0096, status accepted, date 2026-12-31, updates DR-0060, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0096 under
      `relations.updated_by` and the passage DR-0096 adds ends with an "(Added to by DR-0096.)"
      mark with its link.
- [x] 2.3 Record DR-0096 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0090, DR-0094, DR-0096" and a DR-0096 row as
      Accepted on 2026-12-31 between DR-0095 and DR-0097.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
