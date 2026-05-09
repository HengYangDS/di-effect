"""Effect functions for the effect patterns example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure as Err
from di_effect_core.result.outcomes import Success as Ok
from examples.foundations._effect_patterns.database import Database
from examples.foundations._effect_patterns.notifications import EmailService

# ============================================================================
# Public API
# ============================================================================


def get_user_email(db: Database, user_id: int) -> Result[str, str]:
    """Get user email with error handling."""
    result = db.find_user(user_id)
    if result.is_success():
        user = result.unwrap()
        return Ok(user['email'])
    return Err(result.error)


def send_welcome_email(
    db: Database,
    email_service: EmailService,
    user_id: int,
) -> Result[str, bool]:
    """Send welcome email to user."""
    email_result = get_user_email(db, user_id)
    if email_result.is_failure():
        return Err(email_result.error)

    email = email_result.unwrap()
    subject = 'Welcome!'
    body = 'Hello! Welcome to our platform.'

    return email_service.send_email(email, subject, body)


def send_welcome_email_functional(
    db: Database,
    email_service: EmailService,
    user_id: int,
) -> Result[str, bool]:
    """Send welcome email using functional composition."""
    return (
        db.find_user(user_id)
        .map(lambda user: user['email'])
        .flat_map(
            lambda email: email_service.send_email(
                email, 'Welcome!', 'Hello! Welcome to our platform.'
            )
        )
    )
