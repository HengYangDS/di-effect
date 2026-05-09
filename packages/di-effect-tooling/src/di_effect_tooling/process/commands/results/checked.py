"""Checked command-result helpers.

Responsibility: centralize repo-owned subprocess failure phrasing and success enforcement.
Usage: import from orchestration/helpers that already executed a command and need canonical failure handling.
Boundary: result interpretation only; command execution stays in sibling runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Type

from .access import command_detail
from .access import command_ok

# ============================================================================
# Public API
# ============================================================================


def command_failure_detail(
    result: object,
    *,
    default_detail: str = 'unknown error',
) -> str:
    """Return one canonical failure detail string for a completed command result."""
    detail = command_detail(result)
    return detail or default_detail


def command_failure_message(
    label: str,
    result: object,
    *,
    default_detail: str = 'unknown error',
) -> str:
    """Return one canonical failure message for a completed command result."""
    return f'Failed to {label}: {command_failure_detail(result, default_detail=default_detail)}'


def require_command_ok(
    result: object,
    label: str,
    *,
    default_detail: str = 'unknown error',
    error_type: Type[Exception] = RuntimeError,
) -> object:
    """Return one successful result or raise with canonical failure phrasing."""
    if command_ok(result):
        return result
    raise error_type(
        command_failure_message(
            label,
            result,
            default_detail=default_detail,
        )
    )
