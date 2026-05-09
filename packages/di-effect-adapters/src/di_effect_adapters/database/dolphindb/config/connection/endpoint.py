"""DolphinDB endpoint profile.

Responsibility: Define the normalized endpoint and credential surface for DolphinDB sessions.
Usage: Import when constructing DolphinDB session or session-reuse configuration.
Boundary: Endpoint and credential data only; no runtime connection behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple
from urllib.parse import SplitResult
from urllib.parse import urlsplit

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str

# ============================================================================
# Public API
# ============================================================================


@frozen
class DdbEndpoint:
    """DolphinDB endpoint and credential configuration."""

    address: str
    user: Optional[str] = None
    password: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize endpoint fields."""
        object.__setattr__(
            self,
            'address',
            normalize_non_empty_str(self.address, field='address'),
        )
        object.__setattr__(self, 'user', normalize_optional_str(self.user, field='user'))
        object.__setattr__(
            self,
            'password',
            normalize_optional_str(self.password, field='password'),
        )

    @property
    def host(self) -> str:
        """Return the normalized DolphinDB host token."""
        host, _ = _split_host_port(self.address)
        return host

    @property
    def port(self) -> Optional[int]:
        """Return the normalized DolphinDB port when explicitly present."""
        _, port = _split_host_port(self.address)
        return port


# ============================================================================
# Private Helpers
# ============================================================================


def _split_host_port(address: str) -> Tuple[str, Optional[int]]:
    """Split one endpoint address into host and optional port."""
    parsed = _split_address(address)
    host = str(parsed.hostname or '').strip()
    if not host:
        host = _fallback_host(address)
    try:
        port = parsed.port
    except ValueError:
        port = None
    return host, port


def _split_address(address: str) -> SplitResult:
    """Return one parsed address, with implicit netloc support."""
    candidate = address if '://' in address else f'//{address}'
    return urlsplit(candidate)


def _fallback_host(address: str) -> str:
    """Return one fallback host token when URL parsing cannot resolve it."""
    token = address
    if '://' in token:
        token = token.split('://', 1)[1]
    if '@' in token:
        token = token.rsplit('@', 1)[1]
    return normalize_non_empty_str(token.split(':', 1)[0], field='address')
