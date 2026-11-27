"""HTTP response helpers for API connectors.

Responsibility: Decode raw HTTP response payloads according to connector metadata.
Usage: Import when API connectors need response decoding after transport IO.
Boundary: No request planning or network IO.
"""

# ============================================================================
# Imports
# ============================================================================

import json

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import SOURCE_FORMAT_KEY

# ============================================================================
# Public API
# ============================================================================


def decode_api_payload(
    payload: bytes,
    *,
    fmt: object,
    encoding: str,
) -> object:
    """Decode one HTTP response payload."""
    if not fmt:
        return payload
    fmt_key = normalize_non_empty_str(fmt, field=SOURCE_FORMAT_KEY, lower=True)
    if fmt_key in ("text", "txt"):
        return payload.decode(encoding)
    if fmt_key == "json":
        return json.loads(payload.decode(encoding))
    return payload
