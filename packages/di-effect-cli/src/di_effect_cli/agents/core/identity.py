"""control-plane identity helpers.

Responsibility: Validate and resolve control-plane agent/task identifiers.
Usage: Use get_agent_id() for CLI args/env resolution and validate_task_id() for IDs.
Boundary: Pure helpers; no I/O beyond env lookup.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Any
from typing import Optional

from di_effect_cli.agents.core.constants import TASK_ID_RE

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'get_agent_id',
    'validate_task_id',
]

# ============================================================================
# Public API
# ============================================================================


def get_agent_id(args: Any) -> Optional[str]:
    """Return the agent id from args or environment.

    Args:
        args (Any): Parsed CLI arguments with an agent attribute.

    Returns:
        Optional[str]: Agent id when available.
    """
    agent = getattr(args, 'agent', None)
    return agent or os.environ.get('AGENT_ID')


def validate_task_id(task_id: str) -> Optional[str]:
    """Validate a task identifier string.

    Args:
        task_id (str): Task id to validate.

    Returns:
        Optional[str]: Error message when invalid, otherwise None.
    """
    if not TASK_ID_RE.match(task_id):
        return 'Invalid task id. Use lowercase letters, digits, dash, or underscore.'
    return None

