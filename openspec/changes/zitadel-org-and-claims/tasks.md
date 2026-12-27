# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0088 in the record form. Done when it records the measured Zitadel
      Organization, team claim, user metadata and Actions v2 findings, carries decision id
      DR-0088, status accepted, date 2026-12-27, updates DR-0087, and has the five sections.

## 2. Kit model

- [x] 2.1 Add `di_effect_governance.identity.zitadel_actions.action_claims_response`. Done when a
      Zitadel Actions v2 payload maps to `append_claims` for the contract's kind, actor and
      on-behalf-of claims and invalid payloads are refused.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass and fail when
      the mapping is removed.

## 4. Documentation

- [x] 4.1 Update the governance guide identity section with the Zitadel configuration and the
      mapper. Done when it states the Organization-per-team, scope, metadata keys, Actions v2
      webhook contract and the kit mapping.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff and the governance tests. Done when all pass.
