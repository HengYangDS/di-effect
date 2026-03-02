"""ACP-2 CLI option validators.

Responsibility: Validate ACP-2 CLI option values for command handlers.
Usage: Use as Typer callbacks when defining ACP-2 CLI options.
Boundary: Pure validation; no I/O or state.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.agents.core.constants import PRIORITY_MAX
from di_effect_cli.agents.core.constants import PRIORITY_MIN
from di_effect_cli.agents.core.constants import STATUS_ORDER
from di_effect_tooling.cli.runtime import typer

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'branch_strategy_option',
    'priority_option',
    'release_status_option',
    'status_option',
]

# ============================================================================
# Public API
# ============================================================================


def status_option(value: str) -> str:
    """Validate the ACP-2 status option.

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


def priority_option(value: int) -> int:
    """Validate the ACP-2 priority option.

    Args:
        value (int): Priority value to validate.

    Returns:
        int: Validated priority value.

    Raises:
        typer.BadParameter: When the priority is out of range.
    """
    if value < PRIORITY_MIN or value > PRIORITY_MAX:
        message = 'Priority must be between {0} and {1}.'.format(PRIORITY_MIN, PRIORITY_MAX)
        raise typer.BadParameter(message)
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
    allowed = ('agent', 'task', 'none')
    if value not in allowed:
        message = 'Branch strategy must be one of: {0}.'.format(', '.join(allowed))
        raise typer.BadParameter(message)
    return value
