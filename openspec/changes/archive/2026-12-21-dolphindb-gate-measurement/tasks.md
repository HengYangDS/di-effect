# Tasks

## 1. Measurements

- [x] 1.1 Measure Orca throughput on one loopback node. Done when `bench.py` runs three repeats
      of 5,000,000 ticks through a 60-second `timeSeriesEngine` into a `keyedBuffer` and records
      the timings and output counts in `bench_results3.json`.
- [x] 1.2 Measure checkpoint recovery time and the exactly-once conditions. Done when
      `recovery.py` records the checkpoint configuration, the derived `checkpointMod`, the
      checkpoint job duration and the row and key counts before and after a restart for a
      `buffer` and a `keyedBuffer` graph in `recovery_results_clean.json`.
- [x] 1.3 Read the licence fields and probe for OIDC. Done when `probe_licence_oidc.py` records
      the licence fields and the binary's OAuth, OIDC, OpenID and JWKS strings in
      `licence_oidc_probe.json`.
- [x] 1.4 Attempt an HA stream table cluster. Done when a controller, agent and three data
      nodes are tried and the result, including the licence node-cap refusal, is recorded in
      `cluster_attempt.json`.

## 2. The record

- [x] 2.1 Write DR-0065 in the record form. Done when
      `docs/decisions/dr-0065-dolphindb-gate-measurement.md` carries `decision_id: DR-0065`,
      `decision_status: accepted`, `date: 2026-12-21`, `relations.updates: DR-0060`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0065 under
      `relations.updated_by` and each sentence that DR-0065 adds to ends with an
      "(Added to by DR-0065.)" mark with its link.
- [x] 2.3 Record DR-0065 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0065" and a DR-0065 row as Accepted on 2026-12-21.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
