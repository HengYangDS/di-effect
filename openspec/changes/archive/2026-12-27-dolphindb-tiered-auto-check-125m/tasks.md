# Tasks

## 1. Measurement

- [x] 1.1 Keep the 125-minute cluster probe results and logs. Done when
      `build/evidence/dolphindb-tiered-auto-cluster/cluster_probe_results.json`,
      `cluster_probe.out`, `config/`, `controller.log`, `dnode1.log` and `agent.log` record the
      policy, the 250 polls, the scheduled-job lists and the log lines.

## 2. The record

- [x] 2.1 Write DR-0086 in the record form. Done when the DR-0086 file carries decision id
      DR-0086, status accepted, date 2026-12-27, updates DR-0060, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0086 under
      `relations.updated_by` and the passage DR-0086 adds ends with an "(Added to by DR-0086.)"
      mark with its link.
- [x] 2.3 Record DR-0086 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0086", a DR-0086 row as Accepted on 2026-12-27,
      and stays within the index nonblank line ceiling.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
