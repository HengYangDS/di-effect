"""MCP smoke failure diagnostics.

Responsibility: Extract actionable human-facing hints from MCP smoke stderr logs.
Usage: Import from `di_effect_tooling.mcp.runtime.smoke` when rendering smoke failures.
Boundary: Pure log parsing only; no subprocesses, filesystem mutation, or network I/O.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'diagnose_smoke_failure',
]

# ============================================================================
# Types and Constants
# ============================================================================

_PROTECTED_RESOURCE_MISMATCH_RE = re.compile(
    r'Protected resource (?P<actual>\S+) does not match expected (?P<expected>\S+)'
)
_DISCOVERED_AUTH_SERVER_URL_RE = re.compile(r'Discovered authorization server: (?P<url>\S+)')
_REMOTE_SERVER_URL_RE = re.compile(r'Connecting to remote server: (?P<url>\S+)')
_NON_HTTPS_URL_REJECTED = (
    'Non-HTTPS URLs are only allowed for localhost or when --allow-http flag is provided'
)

# ============================================================================
# Public API
# ============================================================================


def diagnose_smoke_failure(*, name: str, exc: BaseException, errlog_path: Path) -> str:
    """Return a human-facing smoke failure diagnostic.

    Args:
        name (str): MCP server name whose smoke check failed.
        exc (BaseException): Original exception raised by the smoke flow.
        errlog_path (Path): Path to the captured stderr log for the smoke run.

    Returns:
        str: Human-facing smoke failure diagnostic or hint.
    """
    hint = _smoke_failure_hint_from_errlog(name=name, errlog_path=errlog_path)
    if hint:
        return hint
    detail = str(exc).strip()
    if detail:
        return detail
    return '{0} smoke failed. Inspect {1}.'.format(name, errlog_path)


# ============================================================================
# Private Helpers
# ============================================================================


def _smoke_failure_hint_from_errlog(*, name: str, errlog_path: Path) -> str:
    """Extract actionable hints from one smoke stderr log.

    Args:
        name (str): MCP server name whose stderr log is being inspected.
        errlog_path (Path): Path to the stderr log file.

    Returns:
        str: Actionable hint extracted from the log, or an empty string when none match.
    """
    try:
        content = errlog_path.read_text(encoding='utf-8', errors='ignore')
    except OSError:
        content = ''
    if not content:
        return ''
    return (
        _protected_resource_hint(name=name, content=content, errlog_path=errlog_path)
        or _connection_refused_hint(name=name, content=content, errlog_path=errlog_path)
        or _non_https_url_hint(name=name, content=content, errlog_path=errlog_path)
    )


def _protected_resource_hint(*, name: str, content: str, errlog_path: Path) -> str:
    """Return one protected-resource mismatch hint."""
    match = _PROTECTED_RESOURCE_MISMATCH_RE.search(content)
    if not match:
        return ''
    actual = match.group('actual')
    expected = match.group('expected')
    if name == 'youtrack':
        return (
            'YouTrack MCP auth resolved protected resource {0} while config expected {1}. '
            'The local YouTrack runtime likely still advertises a stale Hub/MCP base URL; '
            'align YOUTRACK_MCP_URL and DI_EFFECT_YOUTRACK_PORT, or reset '
            'var/tools/youtrack/{{conf,data}}, then retry. Inspect {2}.'
        ).format(actual, expected, errlog_path)
    return '{0} MCP auth resolved protected resource {1} while config expected {2}. Inspect {3}.'.format(
        name, actual, expected, errlog_path
    )


def _connection_refused_hint(*, name: str, content: str, errlog_path: Path) -> str:
    """Return one connection-refused hint."""
    if 'ECONNREFUSED' not in content:
        return ''
    auth_match = _DISCOVERED_AUTH_SERVER_URL_RE.search(content)
    auth_url = auth_match.group('url') if auth_match else ''
    remote_match = _REMOTE_SERVER_URL_RE.search(content)
    remote_url = remote_match.group('url') if remote_match else ''
    if name == 'youtrack' and auth_url:
        if remote_url:
            return (
                'YouTrack MCP auth server {0} refused the connection while the MCP endpoint {1} '
                'was being initialized. The local YouTrack runtime likely still advertises a stale '
                'or unavailable Hub auth URL; start or repair the local Hub/auth runtime, or align '
                'the advertised Hub base URL to the active MCP runtime, then retry. Inspect {2}.'
            ).format(auth_url, remote_url, errlog_path)
        return (
            'YouTrack MCP auth server {0} refused the connection. The local YouTrack runtime '
            'likely still advertises a stale or unavailable Hub auth URL; start or repair the '
            'local Hub/auth runtime, or align the advertised Hub base URL to the active MCP '
            'runtime, then retry. Inspect {1}.'
        ).format(auth_url, errlog_path)
    if name == 'youtrack' and remote_url:
        return (
            'YouTrack MCP endpoint {0} refused the connection. The repo-local work-tracking '
            'runtime is not reachable; start or repair the local YouTrack runtime, verify '
            'YOUTRACK_MCP_URL and DI_EFFECT_YOUTRACK_PORT, then retry. Inspect {1}.'
        ).format(remote_url, errlog_path)
    if remote_url:
        return '{0} MCP endpoint {1} refused the connection. Inspect {2}.'.format(
            name, remote_url, errlog_path
        )
    return ''


def _non_https_url_hint(*, name: str, content: str, errlog_path: Path) -> str:
    """Return one non-HTTPS endpoint rejection hint."""
    if _NON_HTTPS_URL_REJECTED not in content:
        return ''
    if name == 'youtrack':
        return (
            'YouTrack MCP rejected a non-local plain HTTP endpoint. Pass --allow-http to '
            'mcp-remote for trusted local Docker hostnames such as host.docker.internal, '
            'or switch YOUTRACK_MCP_URL to https:// or localhost. Inspect {0}.'
        ).format(errlog_path)
    return (
        '{0} MCP rejected a plain HTTP endpoint on a non-local hostname. Pass '
        '--allow-http or switch the endpoint to https:// or localhost. Inspect {1}.'
    ).format(name, errlog_path)
