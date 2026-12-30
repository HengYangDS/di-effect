---
subject: di-effect:decision:zitadel-webhook-signature
role: decision
state: canonical
decision_id: DR-0103
decision_status: accepted
date: 2026-12-31
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0088
---

# DR-0103: Zitadel Actions v2 Webhook Calls Are Verified by the ZITADEL-Signature Header

## Context

DR-0088 made a Zitadel Actions v2 `rest_call` target's webhook the source of the
`urn:di-effect:*` claims and left the signature check to the webhook service. On 2026-12-31 a
local Zitadel v4.23.2 probe measured the header
(`build/evidence/zitadel-webhook-signature/probe-results.json`): creating a `rest_call` target
with `PAYLOAD_TYPE_JSON` returned a 36-character signing key; each token request called the
webhook with the header `Zitadel-Signature` (the proto and the Go constant name it
`ZITADEL-SIGNATURE`, canonicalized by HTTP, and the docs call it `X-ZITADEL-Signature`) holding
`t=<unix>,v1=<hex>`; the `v1` hex equalled HMAC-SHA256 keyed with the target signing key over
the timestamp, a dot and the raw body, and a body with one appended byte did not match. Zitadel
v4.23.2 `pkg/actions/signing.go` parses comma-separated pairs, ignores unknown keys, skips a
`v1` that is not hex and refuses a timestamp more than 300 seconds old.

## Decision

**The kit verifies the signature header of a Zitadel Actions v2 webhook call with
`di_effect_governance.identity.zitadel_actions.verify_action_signature`, refusing any call that
does not carry a matching `v1` part for a fresh timestamp.**

- **Signature.** `verify_action_signature(payload, header, signing_key, *, now, tolerance=300.0)`
  takes the raw request body bytes, the signature header value, the target signing key and the
  current time. It splits the header on commas, refuses a part without exactly one `=`, ignores
  keys other than `t` and `v1`, skips a `v1` part that is not hex, and requires a numeric `t`
  and at least one `v1` part.
- **Check.** It recomputes HMAC-SHA256 keyed with the UTF-8 bytes of the signing key over
  `<t>.` followed by the raw body bytes and accepts when any `v1` part equals it under
  `hmac.compare_digest` and the elapsed time since the timestamp is at most `tolerance`; a
  timestamp exactly at the tolerance is accepted, matching Zitadel's `time.Since(t) > tolerance`
  test.
- **Refusal.** Every refusal raises `ActionSignatureError(ValueError)` with the reason: a
  missing header, a malformed part, no timestamp, a timestamp that is not ASCII digits, no
  usable `v1` part, a timestamp outside the tolerance, a signature that does not match, a blank
  signing key and a negative tolerance. A signing key or header that is not a string or a
  payload that is not bytes raises `TypeError`. A v1 part that is not hex, including a non-ASCII
  one, is skipped as Zitadel skips it, and a future timestamp with a matching signature is
  accepted, as Zitadel accepts it.
- **Boundary.** The function is pure: the webhook service that reads the request, finds the
  header by a case-insensitive name match and passes the raw body is a later change; JWT and
  JWE payload types, signing-key rotation and owner configuration stay out of this record.

## Alternatives Rejected

- **Verifying inside a webhook service only.** The kit owns the Actions payload mapping and the
  claim contract; the verification shares that contract and is testable without a server.
- **The JWT payload type, whose body is verified against the instance JWKS.** The target and the
  probe use the default JSON payload type with a per-target signing key; JWT stays a later
  option.
- **Refusing a future timestamp or repeating the signature check in the HTTP layer.** The
  function mirrors Zitadel's own validator so a call Zitadel signs is the call it accepts.

## Consequences and Boundary

DR-0088 is updated in part: `relations.updated_by` lists DR-0103, and the passage DR-0103 adds
under Evidence and Revisit carries "(Added to by DR-0103.)" with its link; the rest of DR-0088
stays in force. The Change `zitadel-webhook-signature` adds the function, its tests, the
data-platform requirement and the guide text. Out of scope and unproved: the webhook service,
JWT or JWE payload types, signing-key rotation, and per-Organization rollout.

## Evidence and Revisit

Measured on 2026-12-31 with ghcr.io/zitadel/zitadel:v4.23.2 and pgvector/pgvector:pg17 on one
host. The ignored local evidence directory `build/evidence/zitadel-webhook-signature` holds
`probe-results.json`, `probe_signature.py`, `webhook_sink.py`, `run_probe.sh`, `sink.jsonl` and
`ticket.out`; the probe's secret files and containers were removed after the run. Source read:
`pkg/actions/signing.go` and `proto/zitadel/action/v2/target.proto` of Zitadel v4.23.2 and the
"Verify Payload Integrity" guide.

Revisit when Zitadel changes the header name or format, when the JWT payload type is chosen,
when signing-key rotation is used, or when the webhook service is built.
