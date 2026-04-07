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
from typing import Tuple
from urllib.parse import urlparse

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'YouTrackEnvConfig',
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
    'extract_bearer_token',
    'is_generic_placeholder_value',
    'is_placeholder_value',
    'resolve_youtrack_env_config',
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
YOUTRACK_PORT_DEFAULT = 8080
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
YOUTRACK_LOCAL_HOSTS = frozenset(
    (
        'localhost',
        '127.0.0.1',
        '::1',
        'host.docker.internal',
    )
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
MAX_TCP_PORT = 65535


@frozen
class YouTrackEnvConfig(object):
    """Normalized YouTrack env contract payload.

    Attributes:
        normalized_env (Mapping[str, str]): Normalized YouTrack-related env values.
        base_url (str): Canonical YouTrack base URL.
        mcp_url (str): Canonical MCP endpoint URL.
        token (str): Resolved bearer token value.
        auth_header (str): Canonical authorization header value.
        project (str): Resolved YouTrack project key.
        runtime_endpoint (str): Effective runtime endpoint used for MCP access.
        runtime_scheme (str): Effective runtime URL scheme.
        runtime_host (str): Effective runtime host.
        runtime_port (int): Effective runtime TCP port.
        is_local_runtime (bool): Whether the runtime target resolves to a local host.
        missing_required_env (Tuple[str, ...]): Missing required YouTrack env names.
        missing_mcp_env (Tuple[str, ...]): Missing MCP-specific env names.
        required_ready (bool): Whether all required YouTrack env names are available.
        mcp_ready (bool): Whether all MCP env names are available.
        has_token (bool): Whether a usable token is available.
        has_auth_header (bool): Whether a usable auth header is available.
    """

    normalized_env: Mapping[str, str]
    base_url: str
    mcp_url: str
    token: str
    auth_header: str
    project: str
    runtime_endpoint: str
    runtime_scheme: str
    runtime_host: str
    runtime_port: int
    is_local_runtime: bool
    missing_required_env: Tuple[str, ...]
    missing_mcp_env: Tuple[str, ...]
    required_ready: bool
    mcp_ready: bool
    has_token: bool
    has_auth_header: bool

    def env_value(self, name: str) -> str:
        """Return one normalized YouTrack env value.

        Args:
            name (str): Env name to resolve from the normalized mapping.

        Returns:
            str: Resolved normalized env value, or an empty string.
        """
        return str(self.normalized_env.get(str(name), '') or '')

    def to_env(self) -> Dict[str, str]:
        """Return one mutable copy of normalized YouTrack env values.

        Returns:
            Dict[str, str]: Mutable copy of the normalized env mapping.
        """
        return {str(key): str(value) for key, value in self.normalized_env.items()}

    def to_status_payload(self) -> Dict[str, object]:
        """Return one redacted status payload safe for diagnostics.

        Returns:
            Dict[str, object]: Redacted diagnostic payload safe to log.
        """
        return {
            'base_url': self.base_url,
            'mcp_url': self.mcp_url,
            'project': self.project,
            'runtime_endpoint': self.runtime_endpoint,
            'runtime_scheme': self.runtime_scheme,
            'runtime_host': self.runtime_host,
            'runtime_port': self.runtime_port,
            'is_local_runtime': self.is_local_runtime,
            'required_ready': self.required_ready,
            'mcp_ready': self.mcp_ready,
            'missing_required_env': list(self.missing_required_env),
            'missing_mcp_env': list(self.missing_mcp_env),
            'has_token': self.has_token,
            'has_auth_header': self.has_auth_header,
        }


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


def resolve_youtrack_env_config(
    env: Mapping[str, str],
    *,
    source_env: Optional[Mapping[str, str]] = None,
    fallback_source_env: Optional[Mapping[str, str]] = None,
    merge_source_env: bool = True,
    use_token_fallback: bool = False,
    use_url_fallback: bool = False,
) -> YouTrackEnvConfig:
    """Return one normalized typed YouTrack env config payload.

    Args:
        env (Mapping[str, str]): Environment mapping to normalize.
        source_env (Optional[Mapping[str, str]]): Optional fallback mapping.
        fallback_source_env (Optional[Mapping[str, str]]): Optional env mapping used only for
            token/URL fallback derivation before canonicalization.
        merge_source_env (bool): Whether ``source_env`` should also participate as base input
            values before fallback/canonicalization.
        use_token_fallback (bool): Whether to derive token from MCP auth header.
        use_url_fallback (bool): Whether to derive base URL from MCP endpoint URL.

    Returns:
        YouTrackEnvConfig: Normalized YouTrack env config payload.
    """
    normalized = _merge_env_maps(
        env,
        source_env=source_env if bool(merge_source_env) else None,
    )
    if bool(use_token_fallback) or bool(use_url_fallback):
        _apply_youtrack_mcp_fallbacks(
            normalized,
            source_env=(fallback_source_env if fallback_source_env is not None else source_env),
            use_token_fallback=bool(use_token_fallback),
            use_url_fallback=bool(use_url_fallback),
        )
    _canonicalize_youtrack_env(normalized, source_env=source_env)

    youtrack_env = _extract_youtrack_env_subset(normalized)
    base_url = str(youtrack_env.get(YOUTRACK_URL_ENV, '') or '').strip()
    mcp_url = str(youtrack_env.get(YOUTRACK_MCP_URL_ENV, '') or '').strip()
    token = str(youtrack_env.get(YOUTRACK_TOKEN_ENV, '') or '').strip()
    auth_header = str(youtrack_env.get(YOUTRACK_MCP_AUTH_ENV, '') or '').strip()
    project = str(youtrack_env.get(YOUTRACK_PROJECT_ENV, '') or '').strip()
    runtime_endpoint, runtime_scheme, runtime_host, runtime_port, is_local_runtime = (
        _resolve_youtrack_runtime_details(youtrack_env)
    )
    missing_required_env = _missing_youtrack_env_names(YOUTRACK_REQUIRED_ENV, youtrack_env)
    missing_mcp_env = _missing_youtrack_env_names(YOUTRACK_MCP_ENV, youtrack_env)
    has_token = YOUTRACK_TOKEN_ENV not in missing_required_env
    has_auth_header = YOUTRACK_MCP_AUTH_ENV not in missing_mcp_env
    return YouTrackEnvConfig(
        normalized_env=youtrack_env,
        base_url=base_url,
        mcp_url=mcp_url,
        token=token,
        auth_header=auth_header,
        project=project,
        runtime_endpoint=runtime_endpoint,
        runtime_scheme=runtime_scheme,
        runtime_host=runtime_host,
        runtime_port=runtime_port,
        is_local_runtime=is_local_runtime,
        missing_required_env=missing_required_env,
        missing_mcp_env=missing_mcp_env,
        required_ready=not missing_required_env,
        mcp_ready=not missing_mcp_env,
        has_token=has_token,
        has_auth_header=has_auth_header,
    )


def _apply_youtrack_mcp_fallbacks(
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
            derived = _derive_youtrack_base_url_from_mcp_url(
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


def _derive_youtrack_base_url_from_mcp_url(raw: str) -> str:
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


def _derive_youtrack_mcp_url_from_base_url(raw: str) -> str:
    """Derive MCP endpoint URL from one YouTrack base URL.

    Args:
        raw (str): Base URL to normalize.

    Returns:
        str: MCP endpoint URL rooted at the same origin.
    """
    text = str(raw or '').strip()
    if not text:
        return ''
    parsed = urlparse(text)
    if not parsed.scheme or not parsed.netloc:
        return ''
    path = str(parsed.path or '').rstrip('/')
    mcp_path = path if path.endswith('/mcp') else '{0}/mcp'.format(path) if path else '/mcp'
    return parsed._replace(path=mcp_path, params='', query='', fragment='').geturl()


def _canonicalize_youtrack_env(
    env: Dict[str, str],
    *,
    source_env: Optional[Mapping[str, str]] = None,
) -> None:
    """Canonicalize YouTrack env aliases in place.

    Args:
        env (Dict[str, str]): Environment mapping mutated in place.
        source_env (Optional[Mapping[str, str]]): Optional fallback mapping.
    """
    merged: Dict[str, str] = {}
    if source_env is not None:
        for key, value in source_env.items():
            merged[str(key)] = str(value)
    for key, value in env.items():
        merged[str(key)] = str(value)

    auth_header = str(merged.get(YOUTRACK_MCP_AUTH_ENV, '') or '').strip()
    token = str(merged.get(YOUTRACK_TOKEN_ENV, '') or '').strip()
    if is_placeholder_value(auth_header) and not is_placeholder_value(token):
        canonical_auth = 'Bearer {0}'.format(token)
        env[YOUTRACK_MCP_AUTH_ENV] = canonical_auth
        merged[YOUTRACK_MCP_AUTH_ENV] = canonical_auth

    canonical_mcp_url = _resolve_canonical_youtrack_mcp_url(merged)
    if canonical_mcp_url:
        current_mcp_url = str(merged.get(YOUTRACK_MCP_URL_ENV, '') or '').strip()
        if canonical_mcp_url != current_mcp_url:
            env[YOUTRACK_MCP_URL_ENV] = canonical_mcp_url
            merged[YOUTRACK_MCP_URL_ENV] = canonical_mcp_url

    canonical_base_url = _resolve_canonical_youtrack_base_url(merged)
    if canonical_base_url:
        current_base_url = str(merged.get(YOUTRACK_URL_ENV, '') or '').strip()
        if canonical_base_url != current_base_url:
            env[YOUTRACK_URL_ENV] = canonical_base_url
            merged[YOUTRACK_URL_ENV] = canonical_base_url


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


def _merge_env_maps(
    env: Mapping[str, str],
    *,
    source_env: Optional[Mapping[str, str]] = None,
) -> Dict[str, str]:
    merged: Dict[str, str] = {}
    if source_env is not None:
        for key, value in source_env.items():
            merged[str(key)] = str(value)
    for key, value in env.items():
        merged[str(key)] = str(value)
    return merged


def _extract_youtrack_env_subset(env: Mapping[str, str]) -> Dict[str, str]:
    keys = (
        YOUTRACK_URL_ENV,
        YOUTRACK_TOKEN_ENV,
        YOUTRACK_PROJECT_ENV,
        YOUTRACK_PORT_ENV,
        YOUTRACK_MCP_URL_ENV,
        YOUTRACK_MCP_AUTH_ENV,
    )
    return {key: str(env.get(key, '') or '').strip() for key in keys}


def _missing_youtrack_env_names(
    required_env: Sequence[str],
    environ: Mapping[str, str],
) -> Tuple[str, ...]:
    missing = []
    for name in required_env:
        raw = str(environ.get(name, '') or '')
        if is_placeholder_value(raw):
            missing.append(str(name))
    return tuple(missing)


def _resolve_youtrack_runtime_details(env: Mapping[str, str]) -> Tuple[str, str, str, int, bool]:
    raw_mcp_url = str(env.get(YOUTRACK_MCP_URL_ENV, '') or '').strip()
    env_port = _parse_port(str(env.get(YOUTRACK_PORT_ENV, '') or ''))
    if raw_mcp_url:
        parsed = urlparse(raw_mcp_url)
        scheme = str(parsed.scheme or 'http').strip() or 'http'
        host = str(parsed.hostname or 'localhost').strip() or 'localhost'
        port = (
            parsed.port or _scheme_default_port(parsed.scheme) or env_port or YOUTRACK_PORT_DEFAULT
        )
        return raw_mcp_url, scheme, host, port, _is_local_youtrack_host(host)
    port = env_port or YOUTRACK_PORT_DEFAULT
    endpoint = _build_youtrack_url(
        scheme='http',
        host='localhost',
        port=port,
        path='/mcp',
    )
    return endpoint, 'http', 'localhost', port, True


def _resolve_canonical_youtrack_mcp_url(env: Mapping[str, str]) -> str:
    raw_mcp_url = str(env.get(YOUTRACK_MCP_URL_ENV, '') or '').strip()
    raw_base_url = str(env.get(YOUTRACK_URL_ENV, '') or '').strip()
    parsed_mcp_url = _parse_url(raw_mcp_url)
    parsed_base_url = _parse_url(raw_base_url)
    env_port = _parse_port(str(env.get(YOUTRACK_PORT_ENV, '') or ''))

    if parsed_mcp_url is not None and _is_local_youtrack_host(parsed_mcp_url.hostname):
        port = env_port or parsed_mcp_url.port or _scheme_default_port(parsed_mcp_url.scheme)
        return _build_youtrack_url(
            scheme=parsed_mcp_url.scheme or 'http',
            host=parsed_mcp_url.hostname or 'localhost',
            port=port or YOUTRACK_PORT_DEFAULT,
            path='/mcp',
        )

    if raw_mcp_url and not is_placeholder_value(raw_mcp_url):
        return ''

    if parsed_base_url is not None:
        if _is_local_youtrack_host(parsed_base_url.hostname):
            port = env_port or parsed_base_url.port or _scheme_default_port(parsed_base_url.scheme)
            return _build_youtrack_url(
                scheme=parsed_base_url.scheme or 'http',
                host=parsed_base_url.hostname or 'localhost',
                port=port or YOUTRACK_PORT_DEFAULT,
                path='/mcp',
            )
        if not is_placeholder_value(raw_base_url):
            return _derive_youtrack_mcp_url_from_base_url(raw_base_url)

    if env_port is None or not is_placeholder_value(raw_base_url):
        return ''
    return _build_youtrack_url(
        scheme='http',
        host='localhost',
        port=env_port,
        path='/mcp',
    )


def _resolve_canonical_youtrack_base_url(env: Mapping[str, str]) -> str:
    raw_base_url = str(env.get(YOUTRACK_URL_ENV, '') or '').strip()
    parsed_base_url = _parse_url(raw_base_url)
    env_port = _parse_port(str(env.get(YOUTRACK_PORT_ENV, '') or ''))
    if parsed_base_url is not None and _is_local_youtrack_host(parsed_base_url.hostname):
        port = env_port or parsed_base_url.port or _scheme_default_port(parsed_base_url.scheme)
        return _build_youtrack_url(
            scheme=parsed_base_url.scheme or 'http',
            host=parsed_base_url.hostname or 'localhost',
            port=port or YOUTRACK_PORT_DEFAULT,
        )
    if not is_placeholder_value(raw_base_url):
        return ''
    return _derive_youtrack_base_url_from_mcp_url(
        str(env.get(YOUTRACK_MCP_URL_ENV, '') or '').strip()
    )


def _build_youtrack_url(*, scheme: str, host: str, port: int, path: str = '') -> str:
    normalized_path = str(path or '').strip()
    if normalized_path and not normalized_path.startswith('/'):
        normalized_path = '/' + normalized_path
    return '{0}://{1}:{2}{3}'.format(
        str(scheme or 'http').strip() or 'http',
        str(host or 'localhost').strip() or 'localhost',
        int(port),
        normalized_path,
    )


def _is_local_youtrack_host(raw: Optional[str]) -> bool:
    token = str(raw or '').strip().lower()
    return token in YOUTRACK_LOCAL_HOSTS


def _parse_port(raw: str) -> Optional[int]:
    token = str(raw or '').strip()
    if not token:
        return None
    try:
        value = int(token)
    except ValueError:
        return None
    if value <= 0 or value > MAX_TCP_PORT:
        return None
    return value


def _parse_url(raw: str):
    parsed = urlparse(str(raw or '').strip())
    if not parsed.scheme or not parsed.netloc:
        return None
    return parsed


def _scheme_default_port(raw: str) -> Optional[int]:
    scheme = str(raw or '').strip().lower()
    if scheme == 'https':
        return 443
    if scheme == 'http':
        return 80
    return None
