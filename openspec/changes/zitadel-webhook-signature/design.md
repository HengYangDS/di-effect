# Design: Zitadel Actions v2 Webhook Signature Verification

## Context

DR-0088 made an Actions v2 `rest_call` target's webhook the source of the `urn:di-effect:*`
claims and left the signature check to the webhook service. Measured on 2026-12-31 against local
Zitadel v4.23.2 (`build/evidence/zitadel-webhook-signature/probe-results.json`): creating a
`rest_call` target with `PAYLOAD_TYPE_JSON` returned a 36-character `signingKey`; each token
request made Zitadel POST to the webhook with the header `Zitadel-Signature` (the proto comment
and the Go constant say `ZITADEL-Signature` and the docs say `X-ZITADEL-Signature`) holding
`t=<unix>,v1=<hex>`; the `v1` hex equalled HMAC-SHA256 keyed with the signing key over
`f"{t}." + raw body`, and a body with one appended byte did not match. Zitadel v4.23.2
`pkg/actions/signing.go` parses comma-separated pairs, ignores unknown keys, skips a `v1` that
is not hex, and refuses a timestamp more than 300 seconds old.

## Goals / Non-Goals

- Goals: verify the Actions v2 signature header in the kit; tests; a decision record; the spec
  delta and guide text.
- Non-Goals: the webhook HTTP service; the JWT and JWE payload types; signing-key rotation or
  owner configuration; reading the header from an HTTP request (the caller passes it).

## Decisions

- **One function beside the mapper.** `verify_action_signature` in
  `identity/zitadel_actions.py`, which already owns the Zitadel Actions payload shape, takes the
  raw body, the header, the signing key, `now` and `tolerance` (default 300 seconds). It raises
  `ActionSignatureError(ValueError)` on any refusal and returns `None` when accepted. The caller
  extracts the header by any case-insensitive name match on `Zitadel-Signature`.
- **Mirror Zitadel's own validator.** The header is split on commas; each part must split on
  `=` into a key and a value or the header is malformed; keys other than `t` and `v1` are
  ignored; a `v1` value that does not decode as hex is skipped; the signature is recomputed as
  HMAC-SHA256 keyed with the UTF-8 bytes of the signing key over `<t>.` followed by the raw
  body bytes; any `v1` part equal to it is accepted. The body MUST be the raw bytes received,
  not a re-serialized JSON object.
- **Time bound.** A header without a numeric `t` is refused. A timestamp older than `tolerance`
  seconds before `now` is refused; exactly at the tolerance is accepted, matching Zitadel's
  `time.Since(t) > tolerance` test.
- **Refusals.** A blank signing key, a negative tolerance, a missing header, a header without
  any usable `v1`, a malformed pair, a non-ASCII or non-numeric timestamp, an out-of-tolerance
  timestamp and a signature for another key or body each raise `ActionSignatureError`; the
  messages name the reason. A signing key, header or payload of the wrong type raises
  `TypeError`. Comparison uses `hmac.compare_digest`. A future timestamp with a matching
  signature is accepted, as Zitadel's validator accepts it.

## Survey

`tool-survey "Zitadel Actions v2 webhook signature verification (HMAC-SHA256 ZITADEL-Signature
header) in the di-effect governance kit"` ran on 2026-12-31: no installed Skill, library entry or
CLI provides the Zitadel header verification; the standard library's `hmac` covers the
cryptographic step.

## Risks / Trade-offs

- The contract omits a future-timestamp bound, as Zitadel's own validator does; a leaked key
  would allow a fresh timestamp anyway, so the check protects integrity against callers without
  the key.
- The function trusts the caller to pass the raw body and the configured signing key; the
  webhook service that reads the request is a later change.

## Migration Plan

None: one function and its tests added to an existing module.
