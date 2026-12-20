# Tasks

## 1. Measurements

- [x] 1.1 Measure Arrow upload and pull speed with DECIMAL128 and naive timestamps. Done when a
      loopback run of `gate_arrow.py` on one million rows returns the timings and the fidelity
      comparison in `arrow_results.json`.
- [x] 1.2 Measure query speed and resource use on a five-million-row wide table. Done when
      `gate_query.py` records query duration, peak query memory and read bytes for four queries
      from `system.query_log`.
- [x] 1.3 Run the DuckLake bridge round trip with checksums. Done when `gate_ducklake.py` shows
      matching per-row hashes, exact decimal sum and timestamp bounds across the Parquet and
      Arrow hops.
- [x] 1.4 Test JWT authentication on the open-source server. Done when a Bearer request, a
      `jwt_authenticators` configuration entry and the binary's strings settle whether the
      open-source build carries the authenticator.

## 2. The record

- [x] 2.1 Write DR-0062 in the record form. Done when
      `docs/decisions/dr-0062-clickhouse-gate-measurement.md` carries `decision_id: DR-0062`,
      `decision_status: accepted`, `date: 2026-12-20`, `relations.updates: DR-0061`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0061 as updated in part. Done when it carries `updated_by: DR-0062` under
      `relations` and each gate sentence that DR-0062 adds to ends with an
      "(Added to by DR-0062.)" mark with its link.
- [x] 2.3 Record DR-0062 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0061 row as "Accepted, updated by DR-0062" and a DR-0062 row as Accepted on 2026-12-20.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
