"""Standard CLI error helpers for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from typing import Optional

from scripts._shared._logging import emit
from scripts._shared._logging import is_log_json

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CLIError',
    'debug_enabled',
    'evidence_pointer',
    'report_cli_error',
]

# ============================================================================
# Config
# ============================================================================

DEBUG_ENV = 'DI_EFFECT_CLI_DEBUG'
EVIDENCE_LOG_ENV = 'DI_EFFECT_EVIDENCE_LOG'
EVIDENCE_DIR_ENV = 'DI_EFFECT_EVIDENCE_DIR'

# ============================================================================
# Public API
# ============================================================================


def debug_enabled() -> bool:
    raw = os.getenv(DEBUG_ENV, '')
    return _truthy(raw) if raw else False


def evidence_pointer() -> Optional[str]:
    return os.getenv(EVIDENCE_LOG_ENV) or os.getenv(EVIDENCE_DIR_ENV)


class CLIError(Exception):
    """User-facing CLI error with optional hint and exit code."""

    def __init__(self, message: str, *, exit_code: int = 1, hint: Optional[str] = None) -> None:
        super().__init__(message)
        self.message = message
        self.exit_code = exit_code
        self.hint = hint


def report_cli_error(
    message: str,
    *,
    exit_code: int = 1,
    hint: Optional[str] = None,
    evidence: Optional[str] = None,
) -> int:
    evidence = evidence or evidence_pointer()
    if is_log_json():
        emit(
            message,
            level='error',
            stream=sys.stderr,
            exit_code=exit_code,
            hint=hint,
            evidence=evidence,
        )
        return exit_code
    emit('ERROR: ' + message, level='error', stream=sys.stderr)
    if hint:
        emit('Hint: ' + hint, level='error', stream=sys.stderr)
    if evidence:
        emit('Evidence: ' + evidence, level='error', stream=sys.stderr)
    return exit_code


# ============================================================================
# Helpers
# ============================================================================


def _truthy(value: str) -> bool:
    """Return truthy."""
    return value.strip().lower() in ('1', 'true', 'yes', 'on')
