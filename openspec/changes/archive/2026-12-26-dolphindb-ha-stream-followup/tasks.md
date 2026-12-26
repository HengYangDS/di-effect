# Tasks

## 1. Measurement and reading

- [x] 1.1 Run the DolphinDB 3.00.6 tiered-storage probe in a single-machine cluster container.
      Done when `build/evidence/dolphindb-tiered/tiered_probe.py` records, in
      `tiered_results.json`, the policy read back, the recovery tasks, the chunk permissions,
      the cold and hot sizes, the cold write refusals, the hot and cold query times and the
      `file:/` against `file:///` path results.
- [x] 1.2 Read the DolphinDB 3.00.6 documentation on HA stream tables, tiered storage,
      setRetentionPolicy, moveHotDataToColdVolume, function configuration, the AWS plugin and
      the startDataNode page. Done when DR-0080 names the mechanism, the benchmark figures,
      the OSS status and the path form it rests on.

## 2. The record

- [x] 2.1 Write DR-0080 in the record form. Done when the DR-0080 file carries decision id
      DR-0080, status accepted, date 2026-12-26, updates DR-0078, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0078 as updated in part. Done when it carries DR-0080 under
      `relations.updated_by` and the passage DR-0080 adds ends with an "(Added to by DR-0080.)"
      mark with its link.
- [x] 2.3 Record DR-0080 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0078 row as "Accepted, updated by DR-0080" and a DR-0080 row as Accepted on
      2026-12-26.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
