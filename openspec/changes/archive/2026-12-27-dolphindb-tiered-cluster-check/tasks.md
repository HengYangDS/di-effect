# Tasks

## 1. Measurement

- [x] 1.1 Run the cluster-mode automatic tiered-storage check probe. Done when
      `build/evidence/dolphindb-cold-volume/probe_cluster_auto.py` records, in
      `probe_cluster_auto_results.json` and `probe_cluster_auto.out`, the policy set time and
      the chunk permissions, row counts, recovery tasks and cold-volume size polled for 80
      minutes.

## 2. The record

- [x] 2.1 Write DR-0085 in the record form. Done when the DR-0085 file carries decision id
      DR-0085, status accepted, date 2026-12-27, updates DR-0060, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0085 under
      `relations.updated_by` and the passage DR-0085 adds ends with an "(Added to by DR-0085.)"
      mark with its link.
- [x] 2.3 Record DR-0085 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0085" and a DR-0085 row as Accepted on
      2026-12-27.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
