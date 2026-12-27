"""Zitadel Actions v2 claim mapping.

Responsibility: turn a Zitadel Actions v2 token-function payload into the claim response Zitadel
appends to the id token, access token and userinfo response.
Usage: the webhook behind a Zitadel Actions v2 call target calls this for the preaccesstoken and
preuserinfo functions.
Boundary: pure mapping only; Zitadel holds the user metadata, verifies the target signature and
writes the claims.
"""

# ============================================================================
# Imports
# ============================================================================

import base64
import binascii
from collections.abc import Mapping

from di_effect_governance.identity.claims import DEFAULT_CLAIM_CONTRACT
from di_effect_governance.identity.claims import ClaimContract

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = ("action_claims_response",)


# ============================================================================
# Public API
# ============================================================================


def action_claims_response(
    payload: Mapping[str, object], *, contract: ClaimContract = DEFAULT_CLAIM_CONTRACT
) -> dict[str, list[dict[str, str]]]:
    """Map a Zitadel Actions v2 token payload to an append_claims response.

    Zitadel sends user metadata values base64-encoded; metadata keys equal the claim names of
    the contract. Only the kind, actor and on-behalf-of metadata keys become claims.
    """
    if not isinstance(payload, Mapping):
        raise TypeError("payload must be a mapping")
    entries = payload.get("user_metadata")
    if entries is None:
        return {"append_claims": []}
    if not isinstance(entries, list):
        raise TypeError("user_metadata must be a list")
    metadata: dict[str, str] = {}
    for entry in entries:
        if not isinstance(entry, Mapping) or not isinstance(entry.get("key"), str):
            raise TypeError("each user_metadata entry must be a mapping with a string key")
        key = entry["key"]
        if key not in _claim_names(contract):
            continue
        if key in metadata:
            raise ValueError(f"duplicate metadata key {key!r}")
        metadata[key] = _decoded_value(key, entry.get("value"))
    return {
        "append_claims": [
            {"key": name, "value": metadata[name]}
            for name in _claim_names(contract)
            if name in metadata
        ]
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _claim_names(contract: ClaimContract) -> tuple[str, str, str]:
    return (contract.kind_claim, contract.actor_claim, contract.on_behalf_of_claim)


def _decoded_value(key: str, value: object) -> str:
    """Return the decoded non-empty metadata value or refuse it."""
    if not isinstance(value, str):
        raise TypeError(f"metadata {key!r} must have a base64 string value")
    try:
        text = base64.b64decode(value, validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError) as error:
        raise ValueError(f"metadata {key!r} is not base64-encoded UTF-8") from error
    if not text.strip():
        raise ValueError(f"metadata {key!r} must be non-empty")
    return text.strip()
