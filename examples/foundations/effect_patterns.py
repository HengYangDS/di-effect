"""Effect Composition Example.

Demonstrates how to compose effects for functional error handling.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure as Err
from di_effect_core.result.outcomes import Success as Ok

# ============================================================================
# Services Definition
# ============================================================================


class Database:
    """Simulated database service."""

    def __init__(self) -> None:
        self.users: dict[int, dict[str, str | int]] = {
            1: {'id': 1, 'name': 'Alice', 'email': 'alice@example.com'},
            2: {'id': 2, 'name': 'Bob', 'email': 'bob@example.com'},
        }

    def find_user(self, user_id: int) -> Result[str, dict]:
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
        print(f'[Email] To: {to}')
        print(f'[Email] Subject: {subject}')
        print(f'[Email] Body: {body}')
        return Ok(True)


# ============================================================================
# Effect Functions
# ============================================================================


def get_user_email(db: Database, user_id: int) -> Result[str, str]:
    """Get user email with error handling."""
    result = db.find_user(user_id)
    if result.is_success():
        user = result.unwrap()
        return Ok(user['email'])
    return Err(result.error)


def send_welcome_email(
    db: Database, email_service: EmailService, user_id: int
) -> Result[str, bool]:
    """Send welcome email to user."""
    email_result = get_user_email(db, user_id)
    if email_result.is_failure():
        return Err(email_result.error)

    email = email_result.unwrap()
    subject = 'Welcome!'
    body = 'Hello! Welcome to our platform.'

    return email_service.send_email(email, subject, body)


# ============================================================================
# Effect Composition with map/flat_map
# ============================================================================


def send_welcome_email_functional(
    db: Database, email_service: EmailService, user_id: int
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


# ============================================================================
# Examples
# ============================================================================


def example_basic_composition():
    """Demonstrate basic effect composition."""

    print('=' * 70)
    print('Example 1: Basic Effect Composition')
    print('=' * 70)
    print()

    db = Database()
    email_service = EmailService()

    # Success case
    print('Case 1: Existing user')
    result = send_welcome_email(db, email_service, 1)
    if result.is_success():
        print('[OK] Email sent successfully')
    else:
        print(f'[ERR] Failed: {result.error}')
    print()

    # Error case
    print('Case 2: Non-existent user')
    result = send_welcome_email(db, email_service, 999)
    if result.is_success():
        print('[OK] Email sent successfully')
    else:
        print(f'[ERR] Failed: {result.error}')
    print()


def example_functional_composition():
    """Demonstrate functional effect composition."""

    print('=' * 70)
    print('Example 2: Functional Composition (map/flat_map)')
    print('=' * 70)
    print()

    db = Database()
    email_service = EmailService()

    print('Case 1: Existing user (functional style)')
    result = send_welcome_email_functional(db, email_service, 1)
    if result.is_success():
        print('[OK] Email sent successfully')
    else:
        print(f'[ERR] Failed: {result.error}')
    print()

    print('Case 2: Non-existent user (functional style)')
    result = send_welcome_email_functional(db, email_service, 999)
    if result.is_success():
        print('[OK] Email sent successfully')
    else:
        print(f'[ERR] Failed: {result.error}')
    print()


# ============================================================================
# Dependency Injection Integration
# ============================================================================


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


def example_di_integration():
    """Demonstrate DI integration with effect composition."""

    print('=' * 70)
    print('Example 3: DI Integration')
    print('=' * 70)
    print()

    injector = Injector()
    injector.register(Database)
    injector.register(EmailService)
    injector.register(NotificationService)

    service = injector.resolve(NotificationService)

    print('Sending notification via DI service:')
    result = service.notify_user(1, 'Your account has been updated!')
    if result.is_success():
        print('[OK] Notification sent')
    else:
        print(f'[ERR] Failed: {result.error}')
    print()


# ============================================================================
# Main
# ============================================================================


def main():
    """Run all effect composition examples."""
    print()
    print('+' + '=' * 68 + '+')
    print('|' + ' ' * 15 + 'Effect Composition Examples' + ' ' * 26 + '|')
    print('+' + '=' * 68 + '+')
    print()

    example_basic_composition()
    example_functional_composition()
    example_di_integration()

    print('=' * 70)
    print('Key Takeaways:')
    print('=' * 70)
    print('1. Effects compose naturally with map() and flat_map()')
    print('2. Errors propagate automatically through the chain')
    print('3. DI integrates seamlessly with effect composition')
    print('4. Functional style reduces boilerplate error checking')
    print('=' * 70)


if __name__ == '__main__':
    main()
