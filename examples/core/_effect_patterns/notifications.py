"""Notification services for the effect patterns example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure as Err
from di_effect_core.result.outcomes import Success as Ok
from examples._runtime.output import example_output

from .database import Database

# ============================================================================
# Public API
# ============================================================================


class EmailService:
    """Simulated email service."""

    def send_email(self, to: str, subject: str, body: str) -> Result[str, bool]:
        """Send email."""
        if "@" not in to:
            return Err(f"Invalid email: {to}")
        output = example_output("di-effect.examples.effect_patterns")
        output.info("[Email] To: {to}", to=to)
        output.info("[Email] Subject: {subject}", subject=subject)
        output.info("[Email] Body: {body}", body=body)
        return Ok(True)


class NotificationService:
    """Service that uses DI to compose effects."""

    def __init__(self, db: Inject[Database], email: Inject[EmailService]) -> None:
        self.db = db
        self.email = email

    def notify_user(self, user_id: int, message: str) -> Result[str, bool]:
        """Notify user with composed effects."""
        return (
            self.db.find_user(user_id)
            .map(lambda user: user["email"])
            .flat_map(lambda email: self.email.send_email(email, "Notification", message))
        )
