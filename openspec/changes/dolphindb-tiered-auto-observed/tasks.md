# Tasks

## 1. Measurement

- [x] 1.1 Run the single-node automatic tiered-storage check probe over a day. Done when
      `build/evidence/dolphindb-cold-volume/probe_auto_24h.py` records, in
      `probe_auto_24h.out` and `probe_auto_24h_results.json`, the policy set time, the
      polling until a chunk turns READ_ONLY, and the server log excerpt in
      `server-log-auto24h-check-excerpt.txt` showing the check range, the move and the
      deletion.

## 2. The record

- [x] 2.1 Write DR-0090 in the record form. Done when the DR-0090 file carries decision id
      DR-0090, status accepted, date 2026-12-27, updates DR-0060, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0090 under
      `relations.updated_by` and the passage DR-0090 adds ends with an "(Added to by DR-0090.)"
      mark with its link.
- [x] 2.3 Record DR-0090 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0090" and a DR-0090 row as Accepted on
      2026-12-27.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
