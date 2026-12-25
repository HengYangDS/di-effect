# Tasks

## 1. Measurement

- [x] 1.1 Run the access token probe against DolphinDB v3.00.6.4 on loopback. Done when
      `build/evidence/dolphindb-o3-gates/probe_ddb_token.py` records, in
      `probe_ddb_token_results.json`, the token creation with an expiry, listing,
      authentication, revocation and expiry, and the `license()` limits.
- [x] 1.2 Read the official edition comparison and the `license` function page. Done when the
      community, community Pro and enterprise limits are taken from dolphindb.cn/product and
      the DolphinDB `license` documentation.

## 2. The record

- [x] 2.1 Write DR-0077 in the record form. Done when
      `docs/decisions/dr-0077-dolphindb-token-and-licence-followup.md` carries
      `decision_id: DR-0077`, `decision_status: accepted`, `date: 2026-12-26`,
      `relations.updates: DR-0076`, and the five sections in order, with no code block, task
      checkbox or embedded HTML.
- [x] 2.2 Mark DR-0076 as updated in part. Done when it carries `updated_by: [DR-0077]` and the
      passage DR-0077 adds ends with an "(Added to by DR-0077.)" mark with its link.
- [x] 2.3 Record DR-0077 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0076 row as "Accepted, updated by DR-0077" and a DR-0077 row as Accepted on 2026-12-26.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
