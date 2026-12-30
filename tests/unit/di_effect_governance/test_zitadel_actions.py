"""Tests for the Zitadel Actions v2 claim response mapping."""

# ============================================================================
# Imports
# ============================================================================

import base64
import hashlib
import hmac

import pytest

from di_effect_governance.identity.claims import ClaimContract
from di_effect_governance.identity.zitadel_actions import ActionSignatureError
from di_effect_governance.identity.zitadel_actions import action_claims_response
from di_effect_governance.identity.zitadel_actions import verify_action_signature

KIND = "urn:di-effect:principal_kind"
ACTOR = "urn:di-effect:actor"
ON_BEHALF = "urn:di-effect:on_behalf_of"


def _payload(metadata: list[dict[str, str]]) -> dict[str, object]:
    return {
        "function": "function/preaccesstoken",
        "org": {"id": "405784133856425219", "name": "team-a"},
        "user": {"id": "405784246062445827"},
        "user_metadata": metadata,
    }


def _entry(key: str, value: str) -> dict[str, str]:
    return {"key": key, "value": base64.b64encode(value.encode()).decode()}


def test_metadata_claims_fill_append_claims_in_contract_order() -> None:
    payload = _payload(
        [
            _entry("unrelated", "ignored"),
            _entry(ON_BEHALF, "person:bob"),
            _entry(ACTOR, "person:alice"),
            _entry(KIND, "agent"),
        ]
    )
    assert action_claims_response(payload) == {
        "append_claims": [
            {"key": KIND, "value": "agent"},
            {"key": ACTOR, "value": "person:alice"},
            {"key": ON_BEHALF, "value": "person:bob"},
        ]
    }


def test_a_custom_contract_names_the_mapped_metadata_keys() -> None:
    contract = ClaimContract(kind_claim="kind", actor_claim="act", on_behalf_of_claim="obo")
    payload = _payload(
        [_entry(KIND, "agent"), _entry("kind", "service_account"), _entry("obo", "x")]
    )
    assert action_claims_response(payload, contract=contract) == {
        "append_claims": [
            {"key": "kind", "value": "service_account"},
            {"key": "obo", "value": "x"},
        ]
    }


def test_a_payload_without_metadata_returns_no_claims() -> None:
    assert action_claims_response({"function": "function/preuserinfo"}) == {"append_claims": []}
    assert action_claims_response(_payload([])) == {"append_claims": []}


def test_invalid_payloads_are_refused() -> None:
    with pytest.raises(TypeError, match="mapping"):
        action_claims_response([])
    with pytest.raises(TypeError, match="list"):
        action_claims_response({"user_metadata": "x"})
    with pytest.raises(TypeError, match="mapping"):
        action_claims_response({"user_metadata": ["x"]})
    with pytest.raises(TypeError, match="base64 string"):
        action_claims_response({"user_metadata": [{"key": KIND, "value": 1}]})
    with pytest.raises(ValueError, match="base64-encoded UTF-8"):
        action_claims_response({"user_metadata": [{"key": KIND, "value": "not base64!"}]})
    with pytest.raises(ValueError, match="non-empty"):
        action_claims_response(_payload([_entry(KIND, " ")]))
    with pytest.raises(ValueError, match="duplicate"):
        action_claims_response(_payload([_entry(KIND, "person"), _entry(KIND, "agent")]))


KEY = "target-signing-key"
BODY = b'{"function":"function/preaccesstoken","user_metadata":[]}'
NOW = 1_800_000_000.0


def _signature(timestamp: int, body: bytes, key: str = KEY) -> str:
    return hmac.new(key.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()


def _header(timestamp: int, body: bytes, key: str = KEY) -> str:
    return f"t={timestamp},v1={_signature(timestamp, body, key)}"


def test_a_correctly_signed_call_is_accepted() -> None:
    timestamp = int(NOW) - 10
    signature = _signature(timestamp, BODY)
    assert verify_action_signature(BODY, _header(timestamp, BODY), KEY, now=NOW) is None
    with_unknown = f"t={timestamp},v0=ignored,v1=nothex,v1={signature}"
    assert verify_action_signature(BODY, with_unknown, KEY, now=NOW) is None
    second = f"t={timestamp},v1={'0' * 64},v1={signature}"
    assert verify_action_signature(BODY, second, KEY, now=NOW) is None
    non_ascii = f"t={timestamp},v1={signature},v1=éé"
    assert verify_action_signature(BODY, non_ascii, KEY, now=NOW) is None
    future = int(NOW) + 120
    assert verify_action_signature(BODY, _header(future, BODY), KEY, now=NOW) is None


def test_a_tampered_wrongly_keyed_or_stale_call_is_refused() -> None:
    timestamp = int(NOW) - 10
    signature = _signature(timestamp, BODY)
    cases = [
        (BODY + b" ", _header(timestamp, BODY), KEY, "does not match"),
        (BODY, _header(timestamp, BODY), "another-key", "does not match"),
        (BODY, _header(int(NOW) - 301, BODY), KEY, "tolerance"),
        (BODY, "", KEY, "missing"),
        (BODY, f"t={timestamp}", KEY, "no v1"),
        (BODY, f"v1={signature}", KEY, "no timestamp"),
        (BODY, f"t={timestamp},v1", KEY, "malformed"),
        (BODY, f"t={timestamp},v1={signature}=x", KEY, "malformed"),
        (BODY, f"t=abc,v1={signature}", KEY, "not an integer"),
        (BODY, f"t=\u00b2,v1={signature}", KEY, "not an integer"),
        (BODY, f"t=\u0662,v1={signature}", KEY, "not an integer"),
        (BODY, f"t={timestamp},v1=nothex", KEY, "no v1"),
        (BODY, f"t={timestamp},v1=éé", KEY, "no v1"),
        (BODY, f"t={timestamp},v1={'0' * 64}", KEY, "does not match"),
    ]
    for body, header, key, message in cases:
        with pytest.raises(ActionSignatureError, match=message):
            verify_action_signature(body, header, key, now=NOW)


def test_a_timestamp_at_the_tolerance_is_accepted() -> None:
    at_boundary = int(NOW) - 300
    verify_action_signature(BODY, _header(at_boundary, BODY), KEY, now=NOW)
    with pytest.raises(ActionSignatureError, match="tolerance"):
        verify_action_signature(BODY, _header(at_boundary - 1, BODY), KEY, now=NOW)


def test_invalid_signature_inputs_are_refused() -> None:
    with pytest.raises(ActionSignatureError, match="signing key"):
        verify_action_signature(BODY, _header(int(NOW), BODY), " ", now=NOW)
    with pytest.raises(TypeError, match="signing key"):
        verify_action_signature(BODY, _header(int(NOW), BODY), 1, now=NOW)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="header"):
        verify_action_signature(BODY, 1, KEY, now=NOW)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="bytes"):
        verify_action_signature("text", _header(int(NOW), BODY), KEY, now=NOW)  # type: ignore[arg-type]
    with pytest.raises(ActionSignatureError, match="tolerance"):
        verify_action_signature(BODY, _header(int(NOW), BODY), KEY, now=NOW, tolerance=-1)
