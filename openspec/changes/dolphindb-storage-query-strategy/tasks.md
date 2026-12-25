# Tasks

## 1. Measurement

- [x] 1.1 Run the DolphinDB compression and query probe. Done when
      `build/evidence/dolphindb-compression/compress_probe.py` records, in
      `compress_results.json`, bytes per row for tick and snapshot under TSDB and OLAP with
      default, tuned and ZSTD compression, the Parquet comparison, and the range and group-by
      query times on TSDB and OLAP.

## 2. The record

- [x] 2.1 Write DR-0078 in the record form. Done when the DR-0078 file carries decision id
      DR-0078, status accepted, date 2026-12-26, updates DR-0060, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0078 under
      `relations.updated_by`, marks the service window and reproducibility horizon answered
      with a link to DR-0078, and the passage DR-0078 adds ends with an "(Added to by
      DR-0078.)" mark with its link.
- [x] 2.3 Record DR-0078 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0078" and a DR-0078 row as Accepted on
      2026-12-26.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
