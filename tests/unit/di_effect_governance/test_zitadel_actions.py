"""Tests for the Zitadel Actions v2 claim response mapping."""

# ============================================================================
# Imports
# ============================================================================

import base64

import pytest

from di_effect_governance.identity.claims import ClaimContract
from di_effect_governance.identity.zitadel_actions import action_claims_response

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
