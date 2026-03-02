"""Service definitions for the effect patterns example."""

# ============================================================================
# Imports
# ============================================================================

import functools
from typing import Dict
from typing import Union

from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure as Err
from di_effect_core.result.outcomes import Success as Ok
from di_effect_stdlib.logging.output import ConsoleOutput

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


class EmailService:
    """Simulated email service."""

    def send_email(self, to: str, subject: str, body: str) -> Result[str, bool]:
        """Send email."""
        if '@' not in to:
            return Err(f'Invalid email: {to}')
        output = _output()
        output.info('[Email] To: {to}', to=to)
        output.info('[Email] Subject: {subject}', subject=subject)
        output.info('[Email] Body: {body}', body=body)
        return Ok(True)


class NotificationService:
    """Service that uses DI to compose effects."""

    def __init__(self, db: Inject[Database], email: Inject[EmailService]):
        self.db = db
        self.email = email

    def notify_user(self, user_id: int, message: str) -> Result[str, bool]:
        """Notify user with composed effects."""
        return (
            self.db.find_user(user_id)
            .map(lambda user: user['email'])
            .flat_map(lambda email: self.email.send_email(email, 'Notification', message))
        )


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.effect_patterns')
