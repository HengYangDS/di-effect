# Tasks

## 1. Measurement

- [x] 1.1 Run the catalog authorization probe on a throwaway PostgreSQL 17.12 cluster. Done when
      `build/evidence/lake-catalog-authorization-gate/probe.py` records in `probe_results.json`
      the reader role's attach, read and refusals; the statistics and inlined rows visible in the
      catalog; the `skip_stats_columns` forms; and the data-path behaviour.
- [x] 1.2 Record the DuckLake and DuckDB versions the probe ran. Done when `probe_results.json`
      holds DuckDB 2.0.1, PostgreSQL 17.12, extension `08089b16dc` and format `1.1`.

## 2. The record

- [x] 2.1 Write DR-0067 in the record form. Done when
      `docs/decisions/dr-0067-lake-catalog-authorization-gate.md` carries `decision_id: DR-0067`,
      `decision_status: accepted`, `date: 2026-12-24`, `relations.updates: DR-0060`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0067 under
      `relations.updated_by` and the passage DR-0067 adds ends with an "(Added to by DR-0067.)"
      mark with its link.
- [x] 2.3 Record DR-0067 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0067" and a DR-0067 row as Accepted on 2026-12-24.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
