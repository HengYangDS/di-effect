"""Work-tracking runtime probe helpers.

Responsibility: Probe local work-tracking runtime endpoints for local-first workflows.
Usage: Import from bootstrap, doctor, or provider-status CLIs before MCP operations.
Boundary: Performs local socket reachability checks only; no provider API requests.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import socket
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from urllib import error as urllib_error
from urllib import request as urllib_request
from urllib.parse import urlparse

from di_effect_tooling.work_tracking.env_contract import YOUTRACK_MCP_AUTH_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_MCP_URL_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_TOKEN_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_URL_ENV
from di_effect_tooling.work_tracking.env_contract import YouTrackEnvConfig
from di_effect_tooling.work_tracking.env_contract import extract_bearer_token
from di_effect_tooling.work_tracking.env_contract import is_placeholder_value
from di_effect_tooling.work_tracking.env_contract import resolve_youtrack_env_config
from di_effect_tooling.work_tracking.provider import resolve_work_provider_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'render_work_provider_runtime_probe_summary',
    'resolve_work_provider_runtime_probe',
]

# ============================================================================
# Types and Constants
# ============================================================================

_LOCAL_HOSTS = {
    '127.0.0.1',
    '::1',
    'host.docker.internal',
    'localhost',
}
_MAX_PORT = 65535

# ============================================================================
# Public API
# ============================================================================


def resolve_work_provider_runtime_probe(
    provider: Optional[str] = None,
    *,
    environ: Optional[Mapping[str, str]] = None,
    timeout_seconds: float = 1.0,
) -> Dict[str, object]:
    """Resolve one provider runtime reachability payload.

    Args:
        provider (Optional[str]): Optional provider override.
        environ (Optional[Mapping[str, str]]): Optional environment mapping override.
        timeout_seconds (float): Timeout in seconds for local runtime probes.

    Returns:
        Dict[str, object]: Normalized runtime probe payload for the selected provider.
    """
    provider_name = resolve_work_provider_name(provider)
    explicit_env = {}
    env_map = dict(os.environ)
    if environ is not None:
        explicit_env = {str(key): str(value) for key, value in environ.items()}
        env_map.update(explicit_env)
    if provider_name != 'youtrack':
        return _build_runtime_probe_payload(
            provider=provider_name,
            runtime_check_required=False,
            runtime_checked=False,
            runtime_ready=True,
            runtime_local_endpoint=False,
            runtime_endpoint='',
            runtime_host='',
            runtime_port=0,
            runtime_detail='provider does not require a local runtime probe',
            runtime_auth_payload=None,
        )

    explicit_remote_runtime = _resolve_explicit_non_local_youtrack_runtime_endpoint(explicit_env)
    if explicit_remote_runtime is not None:
        endpoint, host, port = explicit_remote_runtime
        return _build_runtime_probe_payload(
            provider=provider_name,
            runtime_check_required=False,
            runtime_checked=False,
            runtime_ready=True,
            runtime_local_endpoint=False,
            runtime_endpoint=endpoint,
            runtime_host=host,
            runtime_port=port,
            runtime_detail='non-local endpoint not probed',
            runtime_auth_payload=None,
        )

    youtrack_config = resolve_youtrack_env_config(env_map)
    endpoint, host, port, is_local = _resolve_youtrack_runtime_endpoint(youtrack_config)
    if not is_local:
        return _build_runtime_probe_payload(
            provider=provider_name,
            runtime_check_required=False,
            runtime_checked=False,
            runtime_ready=True,
            runtime_local_endpoint=False,
            runtime_endpoint=endpoint,
            runtime_host=host,
            runtime_port=port,
            runtime_detail='non-local endpoint not probed',
            runtime_auth_payload=None,
        )

    reachable, detail = _probe_tcp_endpoint(host, port, timeout_seconds=timeout_seconds)
    direct_bearer_auth_configured = _has_youtrack_direct_bearer_auth(env_map)
    auth_probe = _resolve_youtrack_auth_runtime_probe(
        endpoint,
        endpoint_ready=reachable,
        timeout_seconds=timeout_seconds,
        direct_bearer_auth_configured=direct_bearer_auth_configured,
    )
    runtime_ready = reachable and (
        bool(auth_probe.get('runtime_auth_ready', True))
        or bool(auth_probe.get('runtime_auth_advisory_only'))
    )
    runtime_detail = detail
    auth_endpoint = str(auth_probe.get('runtime_auth_endpoint') or '').strip()
    auth_detail = str(auth_probe.get('runtime_auth_detail') or '').strip()
    if reachable and bool(auth_probe.get('runtime_auth_checked')) and auth_detail:
        if auth_endpoint:
            runtime_detail = 'local endpoint is reachable; auth {0}: {1}'.format(
                auth_endpoint,
                auth_detail,
            )
        else:
            runtime_detail = auth_detail
    return _build_runtime_probe_payload(
        provider=provider_name,
        runtime_check_required=True,
        runtime_checked=True,
        runtime_ready=runtime_ready,
        runtime_local_endpoint=True,
        runtime_endpoint=endpoint,
        runtime_host=host,
        runtime_port=port,
        runtime_detail=runtime_detail,
        runtime_auth_payload=auth_probe,
    )


def render_work_provider_runtime_probe_summary(payload: Mapping[str, object]) -> str:
    """Render one human-facing runtime probe summary.

    Args:
        payload (Mapping[str, object]): Runtime probe payload to summarize.

    Returns:
        str: Human-facing runtime probe summary line.
    """
    endpoint = str(payload.get('runtime_endpoint') or '').strip()
    detail = str(payload.get('runtime_detail') or '').strip() or '-'
    if bool(payload.get('runtime_checked')):
        status = 'reachable' if bool(payload.get('runtime_ready')) else 'unreachable'
        if endpoint:
            return '{0} {1}: {2}'.format(endpoint, status, detail)
        return '{0}: {1}'.format(status, detail)
    if endpoint:
        return '{0} not probed: {1}'.format(endpoint, detail)
    return detail


# ============================================================================
# Private Helpers
# ============================================================================


def _build_runtime_probe_payload(
    *,
    provider: str,
    runtime_check_required: bool,
    runtime_checked: bool,
    runtime_ready: bool,
    runtime_local_endpoint: bool,
    runtime_endpoint: str,
    runtime_host: str,
    runtime_port: int,
    runtime_detail: str,
    runtime_auth_payload: Optional[Mapping[str, object]],
) -> Dict[str, object]:
    """Return one normalized runtime probe payload.

    Args:
        provider (str): Resolved work-tracking provider name.
        runtime_check_required (bool): Whether a runtime probe is required for the provider.
        runtime_checked (bool): Whether the runtime endpoint was probed.
        runtime_ready (bool): Whether the runtime is considered reachable and usable.
        runtime_local_endpoint (bool): Whether the endpoint is local to the workstation.
        runtime_endpoint (str): Effective runtime endpoint URL.
        runtime_host (str): Effective runtime host name.
        runtime_port (int): Effective runtime port number.
        runtime_detail (str): Human-facing runtime probe detail.
        runtime_auth_payload (Optional[Mapping[str, object]]): Supplemental auth-probe payload.

    Returns:
        Dict[str, object]: Normalized runtime probe payload.
    """
    auth_payload = dict(runtime_auth_payload or {})
    return {
        'provider': provider,
        'runtime_check_required': runtime_check_required,
        'runtime_checked': runtime_checked,
        'runtime_ready': runtime_ready,
        'runtime_local_endpoint': runtime_local_endpoint,
        'runtime_endpoint': runtime_endpoint,
        'runtime_host': runtime_host,
        'runtime_port': runtime_port,
        'runtime_detail': runtime_detail,
        'runtime_auth_check_required': bool(auth_payload.get('runtime_auth_check_required')),
        'runtime_auth_checked': bool(auth_payload.get('runtime_auth_checked')),
        'runtime_auth_ready': bool(auth_payload.get('runtime_auth_ready', True)),
        'runtime_auth_advisory_only': bool(auth_payload.get('runtime_auth_advisory_only')),
        'runtime_auth_endpoint': str(auth_payload.get('runtime_auth_endpoint') or ''),
        'runtime_auth_host': str(auth_payload.get('runtime_auth_host') or ''),
        'runtime_auth_port': _parse_port(str(auth_payload.get('runtime_auth_port') or '')),
        'runtime_auth_detail': str(auth_payload.get('runtime_auth_detail') or ''),
    }


def _resolve_youtrack_runtime_endpoint(config: YouTrackEnvConfig) -> Tuple[str, str, int, bool]:
    """Resolve the effective local YouTrack MCP endpoint from env.

    Args:
        config (YouTrackEnvConfig): Normalized YouTrack env config payload.

    Returns:
        Tuple[str, str, int, bool]: Endpoint URL, host, port, and local-endpoint flag.
    """
    return (
        str(config.runtime_endpoint or ''),
        str(config.runtime_host or ''),
        int(config.runtime_port or 0),
        bool(config.is_local_runtime),
    )


def _resolve_explicit_non_local_youtrack_runtime_endpoint(
    environ: Mapping[str, str],
) -> Optional[Tuple[str, str, int]]:
    """Return one explicit non-local YouTrack runtime endpoint from env overlay.

    Args:
        environ (Mapping[str, str]): Explicit env overlay passed to the runtime probe.

    Returns:
        Optional[Tuple[str, str, int]]: Endpoint URL, host, and port for an explicit
            non-local runtime target, or ``None`` when the overlay does not force one.
    """
    raw_mcp_url = str(environ.get(YOUTRACK_MCP_URL_ENV, '') or '').strip()
    if raw_mcp_url:
        parsed_mcp_url = urlparse(raw_mcp_url)
        host = str(parsed_mcp_url.hostname or '').strip()
        if parsed_mcp_url.scheme and parsed_mcp_url.netloc and host and not _is_local_host(host):
            return (
                raw_mcp_url,
                host,
                parsed_mcp_url.port or _scheme_default_port(parsed_mcp_url.scheme),
            )

    raw_base_url = str(environ.get(YOUTRACK_URL_ENV, '') or '').strip()
    parsed_base_url = urlparse(raw_base_url)
    host = str(parsed_base_url.hostname or '').strip()
    if not parsed_base_url.scheme or not parsed_base_url.netloc or not host or _is_local_host(host):
        return None
    path = str(parsed_base_url.path or '').rstrip('/')
    mcp_path = path if path.endswith('/mcp') else '{0}/mcp'.format(path) if path else '/mcp'
    endpoint = parsed_base_url._replace(
        path=mcp_path,
        params='',
        query='',
        fragment='',
    ).geturl()
    return endpoint, host, parsed_base_url.port or _scheme_default_port(parsed_base_url.scheme)


def _resolve_youtrack_auth_runtime_probe(
    endpoint: str,
    *,
    endpoint_ready: bool,
    timeout_seconds: float,
    direct_bearer_auth_configured: bool,
) -> Dict[str, object]:
    """Resolve one YouTrack auth runtime probe payload.

    Args:
        endpoint (str): YouTrack MCP endpoint that exposed the protected resource metadata.
        endpoint_ready (bool): Whether the main MCP endpoint is reachable.
        timeout_seconds (float): Timeout in seconds for auth-endpoint probes.
        direct_bearer_auth_configured (bool): Whether direct bearer auth is already configured.

    Returns:
        Dict[str, object]: Supplemental auth-runtime probe payload.
    """
    payload = {
        'runtime_auth_check_required': False,
        'runtime_auth_checked': False,
        'runtime_auth_ready': True,
        'runtime_auth_advisory_only': False,
        'runtime_auth_endpoint': '',
        'runtime_auth_host': '',
        'runtime_auth_port': 0,
        'runtime_auth_detail': '',
    }
    if not endpoint_ready:
        return payload
    metadata_url = _build_protected_resource_metadata_url(endpoint)
    metadata_payload, metadata_detail = _load_json_url(
        metadata_url, timeout_seconds=timeout_seconds
    )
    if metadata_payload is None:
        payload.update(
            {
                'runtime_auth_check_required': True,
                'runtime_auth_checked': True,
                'runtime_auth_ready': False,
                'runtime_auth_detail': 'protected-resource metadata unavailable: {0}'.format(
                    metadata_detail
                ),
            }
        )
        return payload

    authorization_servers = metadata_payload.get('authorization_servers')
    auth_url = ''
    if isinstance(authorization_servers, list):
        for item in authorization_servers:
            if isinstance(item, str) and item.strip():
                auth_url = item.strip()
                break
    if not auth_url:
        payload.update(
            {
                'runtime_auth_check_required': True,
                'runtime_auth_checked': True,
                'runtime_auth_ready': False,
                'runtime_auth_detail': (
                    'protected-resource metadata did not declare authorization_servers'
                ),
            }
        )
        return payload

    parsed = urlparse(auth_url)
    auth_host = parsed.hostname or ''
    auth_port = parsed.port or _scheme_default_port(parsed.scheme)
    payload.update(
        {
            'runtime_auth_endpoint': auth_url,
            'runtime_auth_host': auth_host,
            'runtime_auth_port': auth_port,
        }
    )
    if not _is_local_host(auth_host):
        payload.update(
            {
                'runtime_auth_check_required': False,
                'runtime_auth_checked': False,
                'runtime_auth_ready': True,
                'runtime_auth_detail': 'non-local auth endpoint not probed',
            }
        )
        return payload

    reachable, detail = _probe_tcp_endpoint(auth_host, auth_port, timeout_seconds=timeout_seconds)
    advisory_only = bool(direct_bearer_auth_configured) and not reachable
    if advisory_only:
        detail = (
            '{0}; direct bearer auth is configured so this auth endpoint remains advisory only'
        ).format(detail)
    payload.update(
        {
            'runtime_auth_check_required': not advisory_only,
            'runtime_auth_checked': True,
            'runtime_auth_ready': reachable,
            'runtime_auth_advisory_only': advisory_only,
            'runtime_auth_detail': detail,
        }
    )
    return payload


def _has_youtrack_direct_bearer_auth(environ: Mapping[str, str]) -> bool:
    """Return whether direct Bearer auth is configured for the YouTrack MCP endpoint.

    Args:
        environ (Mapping[str, str]): Environment mapping to inspect.

    Returns:
        bool: True when direct bearer auth is configured for the endpoint.
    """
    auth_header = str(environ.get(YOUTRACK_MCP_AUTH_ENV, '') or '').strip()
    token = extract_bearer_token(auth_header)
    if token and not is_placeholder_value(token):
        return True
    direct_token = str(environ.get(YOUTRACK_TOKEN_ENV, '') or '').strip()
    return bool(direct_token) and not is_placeholder_value(direct_token)


def _build_protected_resource_metadata_url(endpoint: str) -> str:
    """Return the OAuth protected-resource metadata URL for one MCP endpoint.

    Args:
        endpoint (str): MCP endpoint URL to transform.

    Returns:
        str: Protected-resource metadata URL for the endpoint, or an empty string.
    """
    parsed = urlparse(str(endpoint or '').strip())
    if not parsed.scheme or not parsed.netloc:
        return ''
    suffix = (parsed.path or '').strip('/')
    if suffix:
        return '{0}://{1}/.well-known/oauth-protected-resource/{2}'.format(
            parsed.scheme,
            parsed.netloc,
            suffix,
        )
    return '{0}://{1}/.well-known/oauth-protected-resource'.format(
        parsed.scheme,
        parsed.netloc,
    )


def _load_json_url(url: str, *, timeout_seconds: float) -> Tuple[Optional[Dict[str, object]], str]:
    """Load one JSON object from a URL for local runtime discovery.

    Args:
        url (str): Metadata URL to load.
        timeout_seconds (float): Timeout in seconds for the HTTP request.

    Returns:
        Tuple[Optional[Dict[str, object]], str]: Decoded JSON object and human-facing status detail.
    """
    if not url:
        return None, 'metadata URL is empty'
    parsed = urlparse(url)
    if parsed.scheme not in {'http', 'https'}:
        return None, 'unsupported metadata URL scheme'
    request = urllib_request.Request(  # noqa: S310 - scheme validated above; local runtime metadata only.
        url,
        headers={'Accept': 'application/json'},
    )
    try:
        with urllib_request.urlopen(  # noqa: S310 - scheme validated above; local runtime metadata only.
            request,
            timeout=timeout_seconds,
        ) as response:
            raw = response.read().decode('utf-8')
    except (OSError, ValueError, urllib_error.URLError) as exc:
        detail = str(exc).strip() or exc.__class__.__name__
        return None, detail
    try:
        payload = json.loads(raw)
    except ValueError as exc:
        return None, str(exc).strip() or 'invalid JSON response'
    if not isinstance(payload, dict):
        return None, 'metadata response is not a JSON object'
    return payload, 'ok'


def _parse_port(raw: str) -> int:
    """Parse a port token and fall back to zero when invalid.

    Args:
        raw (str): Raw port token to parse.

    Returns:
        int: Parsed port number, or zero when the token is invalid.
    """
    text = str(raw or '').strip()
    if not text:
        return 0
    try:
        value = int(text)
    except ValueError:
        return 0
    if value <= 0 or value > _MAX_PORT:
        return 0
    return value


def _scheme_default_port(scheme: str) -> int:
    """Return the default port for one URL scheme.

    Args:
        scheme (str): URL scheme to inspect.

    Returns:
        int: Default port for the scheme, or zero when none is known.
    """
    scheme_name = str(scheme or '').strip().lower()
    if scheme_name == 'https':
        return 443
    if scheme_name == 'http':
        return 80
    return 0


def _is_local_host(host: str) -> bool:
    """Return whether one endpoint host is local.

    Args:
        host (str): Host name to inspect.

    Returns:
        bool: True when the host resolves to a known local address token.
    """
    return str(host or '').strip().lower() in _LOCAL_HOSTS


def _probe_tcp_endpoint(host: str, port: int, *, timeout_seconds: float) -> Tuple[bool, str]:
    """Probe one TCP endpoint and return reachability detail.

    Args:
        host (str): Host name to probe.
        port (int): TCP port to probe.
        timeout_seconds (float): Timeout in seconds for the TCP connection attempt.

    Returns:
        Tuple[bool, str]: Reachability flag and human-facing probe detail.
    """
    try:
        connection = socket.create_connection((host, port), timeout_seconds)
    except OSError as exc:
        detail = str(exc).strip() or exc.__class__.__name__
        lowered = detail.lower()
        if 'refused' in lowered:
            return False, 'local endpoint refused the connection'
        if 'timed out' in lowered:
            return False, 'local endpoint timed out'
        return False, detail
    connection.close()
    return True, 'local endpoint is reachable'
