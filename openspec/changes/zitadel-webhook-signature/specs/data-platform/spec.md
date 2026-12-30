# data-platform Delta

## ADDED Requirements

### Requirement: Zitadel Actions v2 webhook calls are verified by signature

The kit MUST verify a Zitadel Actions v2 webhook call before its payload is mapped: it MUST
parse the request's `Zitadel-Signature` header (`t=<unix seconds>` and one or more `v1=<hex>`
parts separated by commas) and accept it only when a `v1` part equals HMAC-SHA256, keyed with
the target signing key's UTF-8 bytes, over the timestamp, a dot and the raw request body bytes,
and the timestamp is no more than `tolerance` seconds before `now`. Every other call MUST raise
`ActionSignatureError`.

#### Scenario: A correctly signed call is accepted

- GIVEN a raw body, a signing key and a header computed the Zitadel way for a timestamp within
  the tolerance, including a header with an unknown key, several `v1` parts where one matches,
  a non-hex `v1` part, a non-ASCII `v1` part and a future timestamp
- WHEN the call is verified
- THEN each MUST be accepted
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_a_correctly_signed_call_is_accepted

#### Scenario: A tampered, wrongly keyed or stale call is refused

- GIVEN a body changed by one byte, another signing key, a timestamp one second older than the
  tolerance, a missing header, a header without a matching `v1` part (including one whose only
  `v1` part is not hex or not ASCII), a malformed pair and a non-numeric or non-ASCII-digit
  timestamp
- WHEN each call is verified
- THEN each MUST raise `ActionSignatureError`, while a timestamp exactly at the tolerance MUST
  be accepted
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_a_tampered_wrongly_keyed_or_stale_call_is_refused,
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_a_timestamp_at_the_tolerance_is_accepted

#### Scenario: Invalid inputs are refused

- GIVEN a blank signing key and a negative tolerance, a signing key or header that is not a
  string and a payload that is not bytes
- WHEN the call is verified
- THEN the blank key and the negative tolerance MUST raise `ActionSignatureError`, and the
  wrong types MUST raise `TypeError`
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_invalid_signature_inputs_are_refused
