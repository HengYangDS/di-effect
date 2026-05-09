"""Shared provider-operation helpers for external task adapters.

Responsibility: Standardize client construction, state loading, and mutation fallback behavior across external providers.
Usage: Import from provider adapter entrypoints such as GitLab or other external adapters.
Boundary: Provider-agnostic client invocation only; env loading and HTTP details stay in provider modules.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Callable
from typing import Dict
from typing import Optional
from typing import cast

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.work_tracking.tasks.model import TaskState

# ============================================================================
# Types and Constants
# ============================================================================

_STATE_ERROR_STATUS_RE = re.compile(r'status=(\d{3})')
_HTTP_STATUS_UNAUTHORIZED = 401
_HTTP_STATUS_FORBIDDEN = 403
_HTTP_STATUS_NOT_FOUND = 404
_HTTP_STATUS_SERVER_MIN = 500
_HTTP_STATUS_SERVER_MAX = 600

# ============================================================================
# Public API
# ============================================================================


def load_provider_state(
    *,
    provider: str,
    make_client: Callable[[], object],
) -> TaskState:
    """Load normalized task state through one provider client factory."""
    try:
        client = make_client()
        loader = _client_callable(client, 'load_task_state')
        return cast(TaskState, loader())
    except (ConfigError, RuntimeError) as exc:
        return {}, _state_error_metadata(exc, provider=provider)


def run_provider_operation(
    *,
    make_client: Callable[[], object],
    operation: str,
    payload: object,
) -> int:
    """Run one provider mutation through a shared client factory."""
    try:
        client = make_client()
        handler = _client_callable(client, operation)
        return cast(int, handler(payload))
    except (ConfigError, RuntimeError):
        return 1


# ============================================================================
# Private Helpers
# ============================================================================


def _client_callable(client: object, callable_name: str) -> Callable[..., object]:
    candidate = getattr(client, callable_name, None)
    if not callable(candidate):
        message = f'Resolved provider client attribute is not callable: client={type(client).__name__} name={callable_name}'
        raise TypeError(message)
    return cast(Callable[..., object], candidate)


def _state_error_metadata(exc: Exception, *, provider: str) -> Dict[str, object]:
    message = str(exc)
    status = _extract_error_status(message)
    return {
        'state_error': message,
        'state_error_provider': str(provider).strip().lower(),
        'state_error_status': status,
        'state_error_category': _classify_state_error(message, status=status),
    }


def _extract_error_status(message: str) -> Optional[int]:
    match = _STATE_ERROR_STATUS_RE.search(str(message or ''))
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None


def _classify_state_error(  # noqa: PLR0911
    message: str,
    *,
    status: Optional[int],
) -> str:
    text = str(message or '').strip().lower()
    if status == _HTTP_STATUS_UNAUTHORIZED:
        return 'auth'
    if status == _HTTP_STATUS_FORBIDDEN:
        return 'permission'
    if status == _HTTP_STATUS_NOT_FOUND:
        return 'not_found'
    if isinstance(status, int) and _HTTP_STATUS_SERVER_MIN <= status < _HTTP_STATUS_SERVER_MAX:
        return 'provider_server'
    if 'not valid json' in text:
        return 'schema'
    if 'timed out' in text or 'temporary failure' in text or 'name or service not known' in text:
        return 'network'
    if 'reason=' in text:
        return 'network'
    if 'missing env' in text or ('missing' in text and 'environment' in text):
        return 'missing_env'
    return 'unknown'
