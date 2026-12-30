# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0101 in the record form. Done when it records the provisioning call, the
      measured OpenMetadata 2.1.1 behaviour, the safe-payload rule and the out-of-scope items,
      and DR-0095 carries its updated passage.

## 2. Kit change

- [x] 2.1 Add `di_effect_governance.policy.openmetadata_provisioning` with
      `OpenMetadataProvisioning` and `apply_openmetadata_teams`. Done when each payload is PUT
      to `/v1/teams`, a 201 is reported as created and a 200 as existing, the server's refusal
      raises `RuntimeError`, and an unsafe payload is refused before any request.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Live probe

- [x] 4.1 Run `apply_openmetadata_teams` against an OpenMetadata 2.1.1 stack from the repo's
      compose file: a policy list with two teams applied twice, one team renamed between runs.
      Done when the results are saved under
      `build/evidence/openmetadata-team-provisioning/` and the stack is removed.

## 5. Documentation

- [x] 5.1 Update the governance guide. Done when it states the provisioning call, its
      idempotence and the safe-payload rule.

## 6. Checks

- [x] 6.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 7. Review fixes

- [x] 7.1 Fix the independent review findings: make the catalog answer helper public as
      `openmetadata_answer`, derive the name check from `NATIVE_NAME_PREFIX` and
      `SLUG_MAX_LENGTH`, accept only 200 and 201, and add the mid-list refusal, length,
      missing-key, unexpected-status and second-run body tests.
