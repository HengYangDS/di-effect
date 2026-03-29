"""Shared emission helpers for check scripts.

Responsibility: Emit stable failure, error, skip, notice, and success output for terminal users.
Usage: Import emit helpers from check scripts that need governed terminal output.
Boundary: Stream writes only; no validation logic or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple

import di_effect_tooling.cli.check_rendering as _rendering
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'emit_check_error',
    'emit_check_failure_report',
    'emit_check_notice',
    'emit_check_skip',
    'emit_check_success',
    'emit_check_usage',
]

# ============================================================================
# Public API
# ============================================================================


def emit_check_failure_report(
    title: str,
    *,
    rows: Sequence[Tuple[str, Any]] = (),
    issues: Sequence[str] = (),
    hint: Optional[str] = None,
    issue_title: str = 'Issues',
) -> None:
    """Emit one standard failure report for a check script.

    Args:
        title (str): Report title.
        rows (Sequence[Tuple[str, Any]]): Extra summary rows.
        issues (Sequence[str]): Concrete issue list.
        hint (Optional[str]): Optional remediation hint.
        issue_title (str): Title for the issue section.
    """
    emit_report(
        _rendering.render_check_failure_report(
            title,
            rows=rows,
            issues=issues,
            hint=hint,
            issue_title=issue_title,
        ),
        level='error',
    )


def emit_check_usage(title: str, *, usage: str, description: Optional[str] = None) -> None:
    """Emit one structured usage/help report for a check script.

    Args:
        title (str): Human-facing check title.
        usage (str): Canonical command usage string.
        description (Optional[str]): Optional purpose or behavior summary.
    """
    emit_report(_rendering.render_check_usage(title, usage=usage, description=description))


def emit_check_error(title: str, *, reason: str, file: Optional[TextIO] = None) -> None:
    """Emit one compact fatal error line for a check script.

    Args:
        title (str): Human-facing check title.
        reason (str): Fatal error reason.
        file (Optional[TextIO]): Optional output stream override.
    """
    emit_line(
        _rendering.render_check_error(title, reason=reason),
        file=sys.stderr if file is None else file,
        level='error',
    )


def emit_check_notice(title: str, *, notice: str) -> None:
    """Emit one compact adaptive notice line for a check script.

    Args:
        title (str): Human-facing check title.
        notice (str): Adaptive execution note for the user.
    """
    emit_line(_rendering.render_check_notice(title, notice=notice))


def emit_check_skip(title: str, *, reason: str) -> None:
    """Emit one compact skip/no-op line for a check script.

    Args:
        title (str): Human-facing check title.
        reason (str): Why the check did not run.
    """
    emit_line(_rendering.render_check_skip(title, reason=reason))


def emit_check_success(title: str, *, detail: Optional[str] = None) -> None:
    """Emit one compact success line for a check script.

    Args:
        title (str): Human-facing check title.
        detail (Optional[str]): Optional success detail.
    """
    emit_line(_rendering.render_check_success(title, detail=detail))
