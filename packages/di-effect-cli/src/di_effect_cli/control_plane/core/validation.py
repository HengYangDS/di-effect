"""Control-plane CLI value validation.

Responsibility: Validate control-plane CLI option values shared by command handlers and wiring.
Usage: Import concrete validators for Typer callbacks or command-side normalization.
Boundary: Pure validation; no I/O or state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_cli.control_plane.core.constants import NOTE_KIND_ALLOWED
from di_effect_cli.control_plane.core.constants import PRIORITY_MAX
from di_effect_cli.control_plane.core.constants import PRIORITY_MIN
from di_effect_cli.control_plane.core.constants import STATUS_ORDER
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Types and Constants
# ============================================================================

_RISK_BUDGET_ALLOWED = ('low', 'medium', 'high')

# ============================================================================
# Public API
# ============================================================================


def status_option(value: str) -> str:
    """Validate the control-plane status option."""
    if value not in STATUS_ORDER:
        message = 'Status must be one of: {}.'.format(', '.join(STATUS_ORDER))
        raise typer.BadParameter(message)
    return value


def priority_option(value: Optional[int]) -> Optional[int]:
    """Validate the control-plane priority option."""
    if value is None:
        return None
    if value < PRIORITY_MIN or value > PRIORITY_MAX:
        message = f'Priority must be between {PRIORITY_MIN} and {PRIORITY_MAX}.'
        raise typer.BadParameter(message)
    return value


def commit_cadence_minutes_option(value: Optional[int]) -> Optional[int]:
    """Validate the commit cadence minutes option."""
    if value is None:
        return None
    if value <= 0:
        raise typer.BadParameter('Commit cadence minutes must be a positive integer.')
    return value


def release_status_option(value: str) -> str:
    """Validate the release status option, allowing `keep`."""
    if value == 'keep':
        return value
    return status_option(value)


def note_kind_option(value: str) -> str:
    """Validate structured coordination-note kinds."""
    token = str(value or '').strip().lower()
    if not token:
        return 'note'
    if token not in NOTE_KIND_ALLOWED:
        message = 'Note kind must be one of: {}.'.format(', '.join(NOTE_KIND_ALLOWED))
        raise typer.BadParameter(message)
    return token


def force_note_option(value: Optional[str]) -> str:
    """Normalize one force-note option value into a compact single-line note."""
    if value is None:
        return ''
    return ' '.join(str(value).strip().split())


def branch_strategy_option(value: str) -> str:
    """Validate the branch strategy option."""
    if not value:
        return value
    allowed = ('task', 'none')
    if value not in allowed:
        message = 'Branch strategy must be one of: {}.'.format(', '.join(allowed))
        raise typer.BadParameter(message)
    return value


def risk_budget_option(value: Optional[str]) -> Optional[str]:
    """Validate risk budget option."""
    if value is None:
        return None
    normalized = str(value).strip().lower()
    if not normalized:
        return ''
    if normalized not in _RISK_BUDGET_ALLOWED:
        message = 'Risk budget must be one of: {}.'.format(', '.join(_RISK_BUDGET_ALLOWED))
        raise typer.BadParameter(message)
    return normalized
