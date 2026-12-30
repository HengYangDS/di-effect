"""Zitadel Actions v2 claim mapping and webhook signature verification.

Responsibility: turn a Zitadel Actions v2 token-function payload into the claim response Zitadel
appends to the id token, access token and userinfo response, and verify the signature header of
an Actions v2 webhook call.
Usage: the webhook behind a Zitadel Actions v2 call target calls `verify_action_signature` for
the raw request body and signature header, then `action_claims_response` for the preaccesstoken
and preuserinfo functions.
Boundary: pure mapping and signature check only; Zitadel holds the user metadata, signs the call
with the target signing key and writes the claims; no HTTP server is included.
"""

# ============================================================================
# Imports
# ============================================================================

import base64
import binascii
import hashlib
import hmac
from collections.abc import Mapping

from di_effect_governance.identity.claims import DEFAULT_CLAIM_CONTRACT
from di_effect_governance.identity.claims import ClaimContract

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = ("ActionSignatureError", "action_claims_response", "verify_action_signature")

_SIGNATURE_TOLERANCE = 300.0


# ============================================================================
# Public API
# ============================================================================
class ActionSignatureError(ValueError):
    """Raised when a Zitadel Actions v2 webhook signature header or payload is refused."""


def verify_action_signature(
    payload: bytes,
    header: str,
    signing_key: str,
    *,
    now: float,
    tolerance: float = _SIGNATURE_TOLERANCE,
) -> None:
    """Accept a Zitadel-Signature header whose v1 HMAC matches the raw body within the tolerance.

    Zitadel sends `t=<unix>,v1=<hex>` and signs the timestamp, a dot and the raw body with
    HMAC-SHA256 keyed by the target's signing key. Other keys are ignored and a v1 part that is
    not hex is skipped, as Zitadel's own validator does.
    """
    if not isinstance(payload, (bytes, bytearray)):
        raise TypeError("payload must be bytes")
    if not isinstance(header, str):
        raise TypeError("signature header must be a string")
    if not isinstance(signing_key, str):
        raise TypeError("signing key must be a string")
    if not signing_key.strip():
        raise ActionSignatureError("signing key must be a non-empty string")
    if tolerance < 0:
        raise ActionSignatureError("tolerance must not be negative")
    timestamp, signatures = _signature_parts(header)
    if now - timestamp > tolerance:
        raise ActionSignatureError("signature timestamp is outside the tolerance")
    expected = hmac.new(
        signing_key.encode("utf-8"), f"{timestamp}.".encode() + bytes(payload), hashlib.sha256
    ).digest()
    if not any(hmac.compare_digest(expected, signature) for signature in signatures):
        raise ActionSignatureError("signature does not match the payload")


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


def _signature_parts(header: str) -> tuple[int, list[bytes]]:
    """Return the timestamp and the hex-decoded v1 signatures of a signature header."""
    if not header:
        raise ActionSignatureError("signature header is missing")
    timestamp: int | None = None
    signatures: list[bytes] = []
    for part in header.split(","):
        key, separator, value = part.partition("=")
        if not separator or "=" in value:
            raise ActionSignatureError("signature header has a malformed part")
        if key == "t":
            if not (value.isascii() and value.isdigit()):
                raise ActionSignatureError("signature timestamp is not an integer")
            timestamp = int(value)
        elif key == "v1":
            try:
                signatures.append(binascii.unhexlify(value))
            except binascii.Error, ValueError:
                continue
    if timestamp is None:
        raise ActionSignatureError("signature header has no timestamp")
    if not signatures:
        raise ActionSignatureError("signature header has no v1 signature")
    return timestamp, signatures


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
