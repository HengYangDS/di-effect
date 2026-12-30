# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0103 in the record form. Done when it records the measured header, format and
      verification, the tolerance and the out-of-scope items, and DR-0088 carries its updated
      passage.

## 2. Kit change

- [x] 2.1 Add `verify_action_signature` and `ActionSignatureError` to
      `di_effect_governance.identity.zitadel_actions`. Done when a correctly signed call is
      accepted, a tampered, wrongly keyed, stale or malformed call raises `ActionSignatureError`
      and invalid inputs are refused.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide. Done when it states the verification call, the header
      format and the tolerance.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 6. Review fixes

- [x] 6.1 Fix the independent review findings: refuse a non-ASCII `v1` and a non-ASCII-digit
      timestamp with `ActionSignatureError`, raise `TypeError` for a non-string signing key,
      add tests for those inputs, for a header whose only `v1` part is non-hex, and for an
      accepted future timestamp, and align design, spec delta, DR-0103 and the guide wording.
