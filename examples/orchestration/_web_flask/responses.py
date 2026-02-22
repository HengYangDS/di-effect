"""Response helpers for the web flask orchestration example."""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Iterable
from typing import Tuple

from examples.orchestration._web_flask.constants import CONTENT_TYPE

# ============================================================================
# Helpers
# ============================================================================


def _json_response(payload: dict, status: str) -> Tuple[str, list, Iterable[bytes]]:
    """Build a WSGI JSON response."""
    body = json.dumps(payload).encode('utf-8')
    headers = [
        ('Content-Type', CONTENT_TYPE),
        ('Content-Length', str(len(body))),
    ]
    return status, headers, (body,)
