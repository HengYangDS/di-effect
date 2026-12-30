# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0100 in the record form. Done when it records the provisioning call, the
      measured DolphinDB behaviour, the safe-literal rule and the out-of-scope items, and
      DR-0095 carries its "(Added to by DR-0100.)" passage.

## 2. Kit change

- [x] 2.1 Add `di_effect_governance.policy.native_provisioning` with `ScriptRunner`,
      `DolphinDBProvisioning` and `apply_dolphindb_groups`. Done when missing groups are
      created, existing ones skipped, every grant re-issued, unmapped actions reported and
      unsafe literals refused before any script runs.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Live probe

- [x] 4.1 Run `apply_dolphindb_groups` through a real DolphinDB 3.00.6 session in a fresh
      container: two teams, one re-run, a member of the read-only group reading the table and
      refused a write, and a member of the read and write group appending. Done when the results are saved under
      `build/evidence/dolphindb-team-provisioning/` and the container is removed.

## 5. Documentation

- [x] 5.1 Update the governance guide. Done when it states the provisioning call, its
      idempotence and the safe-literal rule.

## 6. Checks

- [x] 6.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 7. Review fixes

- [x] 7.1 Fix the independent review findings: restore the DR index legend paragraph
      (README), derive the grant privilege set from `DOLPHINDB_PRIVILEGES`, add a created
      group to the present set, prove validation precedes execution with a valid group
      first, and align the live-probe task wording with DR-0100.
- [x] 7.2 Rename the module to `dolphindb_provisioning` after the proof's repository isolation
      test refused the undeclared `native_*` prefix family; update DR-0100 and the guide.
