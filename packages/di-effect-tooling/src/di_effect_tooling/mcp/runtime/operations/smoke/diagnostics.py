"""MCP smoke failure diagnostics.

Responsibility: Extract actionable human-facing hints from MCP smoke stderr logs.
Usage: Import from `di_effect_tooling.mcp.runtime.operations.smoke.run` when rendering smoke failures.
Boundary: Pure log parsing only; no subprocesses, filesystem mutation, or network I/O.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_stdlib.io.text import read_text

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
    """Return a human-facing smoke failure diagnostic."""
    hint = _smoke_failure_hint_from_errlog(name=name, errlog_path=errlog_path)
    if hint:
        return hint
    detail = str(exc).strip()
    if detail:
        return detail
    return f'{name} smoke failed. Inspect {errlog_path}.'


# ============================================================================
# Private Helpers
# ============================================================================


def _smoke_failure_hint_from_errlog(*, name: str, errlog_path: Path) -> str:
    try:
        content = read_text(errlog_path, encoding='utf-8', errors='ignore')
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
    match = _PROTECTED_RESOURCE_MISMATCH_RE.search(content)
    if not match:
        return ''
    actual = match.group('actual')
    expected = match.group('expected')
    return f'{name} MCP auth resolved protected resource {actual} while config expected {expected}. Inspect {errlog_path}.'


def _connection_refused_hint(*, name: str, content: str, errlog_path: Path) -> str:
    if 'ECONNREFUSED' not in content:
        return ''
    auth_match = _DISCOVERED_AUTH_SERVER_URL_RE.search(content)
    auth_url = auth_match.group('url') if auth_match else ''
    remote_match = _REMOTE_SERVER_URL_RE.search(content)
    remote_url = remote_match.group('url') if remote_match else ''
    if auth_url:
        if remote_url:
            return (
                f'{name} MCP auth server {auth_url} refused the connection while the MCP endpoint '
                f'{remote_url} was being initialized. Inspect {errlog_path}.'
            )
        return f'{name} MCP auth server {auth_url} refused the connection. Inspect {errlog_path}.'
    if remote_url:
        return f'{name} MCP endpoint {remote_url} refused the connection. Inspect {errlog_path}.'
    return ''


def _non_https_url_hint(*, name: str, content: str, errlog_path: Path) -> str:
    if _NON_HTTPS_URL_REJECTED not in content:
        return ''
    return (
        f'{name} MCP rejected a plain HTTP endpoint on a non-local hostname. Pass '
        f'--allow-http or switch the endpoint to https:// or localhost. Inspect {errlog_path}.'
    )
