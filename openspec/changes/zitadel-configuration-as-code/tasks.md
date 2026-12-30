# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0106 in the record form. Done when it records the measured create, repeat and
      search behaviour, the idempotent application and validation rules and the out-of-scope
      items, and DR-0088 carries its updated passage.

## 2. Kit change

- [x] 2.1 Add `di_effect_governance.policy.zitadel_configuration` with `ZitadelApp`,
      `ZitadelTarget`, `ZitadelExecution`, `ZitadelConfiguration` and
      `apply_zitadel_configuration`. Done when each named resource is searched before creating,
      the execution is set on every run, an invalid declaration is refused before any request
      and an unexpected answer raises `RuntimeError`.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide. Done when it states the configuration call and its
      idempotent behaviour.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 6. Review fixes

- [x] 6.1 Fix the independent review findings: split wrong-type checks into `TypeError`, anchor
      the URL pattern at the end of the string, turn a non-JSON body into `TypeError`, treat an
      empty id as a malformed answer, assert the create payloads and target-search filter in
      the tests, and align the design and spec wording.
