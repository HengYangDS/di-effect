"""Work-tracking env contract helpers.

Responsibility: Centralize GitLab/YouTrack env names, placeholders, and fallbacks.
Usage: Import from provider/task/script layers instead of repeating env literals.
Boundary: Pure helpers only; no filesystem or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from urllib.parse import urlparse

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_WORK_TRACKING_TIMEOUT_SECONDS',
    'GENERIC_PLACEHOLDER_MARKERS',
    'GITLAB_PROJECT_ID_ENV',
    'GITLAB_REQUIRED_ENV',
    'GITLAB_TIMEOUT_DEFAULT',
    'GITLAB_TIMEOUT_ENV',
    'GITLAB_TOKEN_ENV',
    'GITLAB_URL_ENV',
    'YOUTRACK_MCP_ENV',
    'YOUTRACK_MCP_AUTH_ENV',
    'YOUTRACK_MCP_URL_ENV',
    'YOUTRACK_PORT_DEFAULT',
    'YOUTRACK_PORT_ENV',
    'YOUTRACK_PLACEHOLDER_MARKERS',
    'YOUTRACK_PROJECT_ENV',
    'YOUTRACK_REQUIRED_ENV',
    'YOUTRACK_TIMEOUT_DEFAULT',
    'YOUTRACK_TIMEOUT_ENV',
    'YOUTRACK_TOKEN_ENV',
    'YOUTRACK_URL_ENV',
    'apply_youtrack_mcp_fallbacks',
    'derive_youtrack_base_url_from_mcp_url',
    'extract_bearer_token',
    'is_generic_placeholder_value',
    'is_placeholder_value',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_WORK_TRACKING_TIMEOUT_SECONDS = 20

GITLAB_URL_ENV = 'DI_EFFECT_GITLAB_URL'
GITLAB_TOKEN_ENV = 'DI_EFFECT_GITLAB_TOKEN'  # noqa: S105
GITLAB_PROJECT_ID_ENV = 'DI_EFFECT_GITLAB_PROJECT_ID'
GITLAB_TIMEOUT_ENV = 'DI_EFFECT_GITLAB_TIMEOUT_SECONDS'
GITLAB_TIMEOUT_DEFAULT = DEFAULT_WORK_TRACKING_TIMEOUT_SECONDS
GITLAB_REQUIRED_ENV = (
    GITLAB_URL_ENV,
    GITLAB_TOKEN_ENV,
    GITLAB_PROJECT_ID_ENV,
)

YOUTRACK_URL_ENV = 'DI_EFFECT_YOUTRACK_URL'
YOUTRACK_TOKEN_ENV = 'DI_EFFECT_YOUTRACK_TOKEN'  # noqa: S105
YOUTRACK_PROJECT_ENV = 'DI_EFFECT_YOUTRACK_PROJECT'
YOUTRACK_TIMEOUT_ENV = 'DI_EFFECT_YOUTRACK_TIMEOUT_SECONDS'
YOUTRACK_TIMEOUT_DEFAULT = DEFAULT_WORK_TRACKING_TIMEOUT_SECONDS
YOUTRACK_PORT_ENV = 'DI_EFFECT_YOUTRACK_PORT'
YOUTRACK_PORT_DEFAULT = 8081
YOUTRACK_REQUIRED_ENV = (
    YOUTRACK_URL_ENV,
    YOUTRACK_TOKEN_ENV,
    YOUTRACK_PROJECT_ENV,
)
YOUTRACK_MCP_AUTH_ENV = 'YOUTRACK_MCP_AUTH_HEADER'
YOUTRACK_MCP_URL_ENV = 'YOUTRACK_MCP_URL'
YOUTRACK_MCP_ENV = (
    YOUTRACK_MCP_URL_ENV,
    YOUTRACK_MCP_AUTH_ENV,
)
GENERIC_PLACEHOLDER_MARKERS = (
    '__set_me__',
    'change_me',
    'changeme',
    'replace_me',
    'your_token_here',
    '<token>',
    'your_',
)
YOUTRACK_PLACEHOLDER_MARKERS = (
    *GENERIC_PLACEHOLDER_MARKERS,
    'replace',
    'example.com',
)

# ============================================================================
# Public API
# ============================================================================


def is_generic_placeholder_value(raw: str) -> bool:
    """Return whether one env value is empty or still generic-placeholder shaped.

    Args:
        raw (str): Environment value to inspect.

    Returns:
        bool: ``True`` when the value still looks like a generic placeholder.
    """
    return _matches_placeholder_markers(raw, GENERIC_PLACEHOLDER_MARKERS)


def is_placeholder_value(raw: str) -> bool:
    """Return whether one env value is empty or still YouTrack-placeholder shaped.

    Args:
        raw (str): Environment value to inspect.

    Returns:
        bool: ``True`` when the value still looks like a YouTrack placeholder.
    """
    return _matches_placeholder_markers(raw, YOUTRACK_PLACEHOLDER_MARKERS)


def extract_bearer_token(raw: str) -> str:
    """Extract bearer token value from one Authorization header.

    Args:
        raw (str): Authorization header value to parse.

    Returns:
        str: Bearer token value, or an empty string when unavailable.
    """
    text = str(raw or '').strip()
    if not text:
        return ''
    if text.lower().startswith('bearer '):
        return text[7:].strip()
    return ''


def derive_youtrack_base_url_from_mcp_url(raw: str) -> str:
    """Derive REST base URL from one MCP endpoint URL.

    Args:
        raw (str): MCP endpoint URL to normalize.

    Returns:
        str: Scheme and netloc for the corresponding YouTrack base URL.
    """
    text = str(raw or '').strip()
    if not text:
        return ''
    parsed = urlparse(text)
    if not parsed.scheme or not parsed.netloc:
        return ''
    return '{0}://{1}'.format(parsed.scheme, parsed.netloc)


def apply_youtrack_mcp_fallbacks(
    env: Dict[str, str],
    *,
    source_env: Optional[Mapping[str, str]] = None,
    use_token_fallback: bool = True,
    use_url_fallback: bool = True,
) -> Dict[str, bool]:
    """Apply YouTrack token/URL fallbacks into one env mapping.

    Args:
        env (Dict[str, str]): Environment mapping mutated in place.
        source_env (Optional[Mapping[str, str]]): Optional process-level defaults.
        use_token_fallback (bool): Whether to derive the token from MCP auth data.
        use_url_fallback (bool): Whether to derive the base URL from MCP endpoint data.

    Returns:
        Dict[str, bool]: Flags describing which fallback paths were applied.

    ``env`` is mutated in place. ``source_env`` can provide process-level defaults when
    ``env`` only contains a partial overlay.
    """
    merged: Dict[str, str] = {}
    if source_env is not None:
        for key, value in source_env.items():
            merged[str(key)] = str(value)
    for key, value in env.items():
        merged[str(key)] = str(value)

    token_fallback_applied = False
    url_fallback_applied = False

    if use_token_fallback:
        token_raw = str(merged.get(YOUTRACK_TOKEN_ENV, '') or '')
        if is_placeholder_value(token_raw):
            token = extract_bearer_token(str(merged.get(YOUTRACK_MCP_AUTH_ENV, '') or ''))
            if token:
                env[YOUTRACK_TOKEN_ENV] = token
                merged[YOUTRACK_TOKEN_ENV] = token
                token_fallback_applied = True

    if use_url_fallback:
        url_raw = str(merged.get(YOUTRACK_URL_ENV, '') or '')
        if is_placeholder_value(url_raw):
            derived = derive_youtrack_base_url_from_mcp_url(
                str(merged.get(YOUTRACK_MCP_URL_ENV, '') or '')
            )
            if derived:
                env[YOUTRACK_URL_ENV] = derived
                merged[YOUTRACK_URL_ENV] = derived
                url_fallback_applied = True

    return {
        'token_fallback_applied': token_fallback_applied,
        'url_fallback_applied': url_fallback_applied,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _matches_placeholder_markers(raw: str, markers: Sequence[str]) -> bool:
    """Return whether one env value matches any placeholder marker.

    Args:
        raw (str): Environment value to inspect.
        markers (Sequence[str]): Placeholder marker substrings to match.

    Returns:
        bool: ``True`` when any marker is present.
    """
    token = str(raw or '').strip().lower()
    if not token:
        return True
    return any(str(marker).strip().lower() in token for marker in markers)
