"""Control-plane CLI option validators.

Responsibility: Validate control-plane CLI option values for command handlers.
Usage: Use as Typer callbacks when defining control-plane CLI options.
Boundary: Pure validation; no I/O or state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_cli.agents.core.constants import NOTE_KIND_ALLOWED
from di_effect_cli.agents.core.constants import PRIORITY_MAX
from di_effect_cli.agents.core.constants import PRIORITY_MIN
from di_effect_cli.agents.core.constants import STATUS_ORDER
from di_effect_tooling.cli.runtime import typer

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'branch_strategy_option',
    'commit_cadence_minutes_option',
    'note_kind_option',
    'priority_option',
    'risk_budget_option',
    'release_status_option',
    'status_option',
]

# ============================================================================
# Types and Constants
# ============================================================================

RISK_BUDGET_ALLOWED = ('low', 'medium', 'high')

# ============================================================================
# Public API
# ============================================================================


def status_option(value: str) -> str:
    """Validate the control-plane status option.

    Args:
        value (str): Status value to validate.

    Returns:
        str: Validated status value.

    Raises:
        typer.BadParameter: When the status is invalid.
    """
    if value not in STATUS_ORDER:
        message = 'Status must be one of: {0}.'.format(', '.join(STATUS_ORDER))
        raise typer.BadParameter(message)
    return value


def priority_option(value: Optional[int]) -> Optional[int]:
    """Validate the control-plane priority option.

    Args:
        value (Optional[int]): Priority value to validate.

    Returns:
        Optional[int]: Validated priority value, or ``None`` if not provided.

    Raises:
        typer.BadParameter: When the priority is out of range.
    """
    if value is None:
        return None
    if value < PRIORITY_MIN or value > PRIORITY_MAX:
        message = 'Priority must be between {0} and {1}.'.format(PRIORITY_MIN, PRIORITY_MAX)
        raise typer.BadParameter(message)
    return value


def commit_cadence_minutes_option(value: Optional[int]) -> Optional[int]:
    """Validate the commit cadence minutes option.

    Args:
        value (Optional[int]): Cadence in minutes.

    Returns:
        Optional[int]: Validated cadence value.

    Raises:
        typer.BadParameter: When cadence is not positive.
    """
    if value is None:
        return None
    if value <= 0:
        raise typer.BadParameter('Commit cadence minutes must be a positive integer.')
    return value


def release_status_option(value: str) -> str:
    """Validate the release status option, allowing `keep`.

    Args:
        value (str): Release status value to validate.

    Returns:
        str: Validated release status value.
    """
    if value == 'keep':
        return value
    return status_option(value)


def note_kind_option(value: str) -> str:
    """Validate structured coordination-note kinds.

    Args:
        value (str): Note kind token.

    Returns:
        str: Validated note kind.

    Raises:
        typer.BadParameter: When the note kind is invalid.
    """
    token = str(value or '').strip().lower()
    if not token:
        return 'note'
    if token not in NOTE_KIND_ALLOWED:
        message = 'Note kind must be one of: {0}.'.format(', '.join(NOTE_KIND_ALLOWED))
        raise typer.BadParameter(message)
    return token


def branch_strategy_option(value: str) -> str:
    """Validate the branch strategy option.

    Args:
        value (str): Branch strategy value to validate.

    Returns:
        str: Validated branch strategy value.

    Raises:
        typer.BadParameter: When the branch strategy is invalid.
    """
    if not value:
        return value
    allowed = ('task', 'none')
    if value not in allowed:
        message = 'Branch strategy must be one of: {0}.'.format(', '.join(allowed))
        raise typer.BadParameter(message)
    return value


def risk_budget_option(value: Optional[str]) -> Optional[str]:
    """Validate risk budget option.

    Args:
        value (Optional[str]): Risk budget value to validate.

    Returns:
        Optional[str]: Validated risk budget value.

    Raises:
        typer.BadParameter: When the risk budget is invalid.
    """
    if value is None:
        return None
    normalized = str(value).strip().lower()
    if not normalized:
        return ''
    if normalized not in RISK_BUDGET_ALLOWED:
        message = 'Risk budget must be one of: {0}.'.format(', '.join(RISK_BUDGET_ALLOWED))
        raise typer.BadParameter(message)
    return normalized
