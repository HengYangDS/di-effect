"""Standard CLI error helpers for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Optional

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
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
    return get_env_bool(DEBUG_ENV, default=False)


def evidence_pointer() -> Optional[str]:
    return get_env(EVIDENCE_LOG_ENV, default=None) or get_env(EVIDENCE_DIR_ENV, default=None)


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

