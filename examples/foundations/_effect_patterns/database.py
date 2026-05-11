"""Database service for the effect patterns example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Union

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure as Err
from di_effect_core.result.outcomes import Success as Ok

# ============================================================================
# Public API
# ============================================================================


class Database:
    """Simulated database service."""

    def __init__(self) -> None:
        self.users: Dict[int, Dict[str, Union[str, int]]] = {
            1: {'id': 1, 'name': 'Alice', 'email': 'alice@example.com'},
            2: {'id': 2, 'name': 'Bob', 'email': 'bob@example.com'},
        }

    def find_user(self, user_id: int) -> Result[str, Dict[str, Union[str, int]]]:
        """Find user by ID."""
        user = self.users.get(user_id)
        if user:
            return Ok(user)
        return Err(f'User {user_id} not found')
