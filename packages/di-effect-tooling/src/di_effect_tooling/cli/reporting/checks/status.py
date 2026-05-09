"""Status-returning check report helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_usage

# ============================================================================
# Public API
# ============================================================================


def emit_check_usage_status(
    title: str,
    *,
    usage: str,
    description: Optional[str] = None,
) -> int:
    """Emit usage/help and return the standard success status."""
    emit_check_usage(title, usage=usage, description=description)
    return 0


def emit_check_error_with_usage_status(
    title: str,
    *,
    reason: str,
    usage: str,
    description: Optional[str] = None,
    exit_code: int = 2,
) -> int:
    """Emit one error followed by usage/help and return the standard error status."""
    emit_check_error(title, reason=reason)
    emit_check_usage(title, usage=usage, description=description)
    return exit_code
