# Tasks

## 1. Measurement

- [x] 1.1 Run the two-node cluster automatic tiered-storage check probe over a day. Done
      when `build/evidence/dolphindb-cold-volume/probe_cluster_auto_24h.py` records, in
      `probe_cluster_auto_24h.out` and `probe_cluster_auto_24h_results.json`, the policy set
      time and the polling until a chunk turns READ_ONLY, `server-log-cluster-auto24h-check-excerpt.txt`
      shows the check range, the move and the deletion, and
      `probe_cluster_auto_24h_results_post_purge.json` holds the query after the deletion.

## 2. The record

- [x] 2.1 Write DR-0094 in the record form. Done when the DR-0094 file carries decision id
      DR-0094, status accepted, date 2026-12-28, updates DR-0060, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0094 under
      `relations.updated_by` and the passage DR-0094 adds ends with an "(Added to by DR-0094.)"
      mark with its link.
- [x] 2.3 Record DR-0094 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0090, DR-0094" and a DR-0094 row as Accepted on
      2026-12-28.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
