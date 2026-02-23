"""Demo routines for the effect patterns example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.core import Injector

from examples.foundations._effect_patterns.effects import send_welcome_email
from examples.foundations._effect_patterns.effects import send_welcome_email_functional
from examples.foundations._effect_patterns.services import Database
from examples.foundations._effect_patterns.services import EmailService
from examples.foundations._effect_patterns.services import NotificationService

# ============================================================================
# Public API
# ============================================================================


def example_basic_composition() -> None:
    """Demonstrate basic effect composition."""
    print('=' * 70)
    print('Example 1: Basic Effect Composition')
    print('=' * 70)
    print()

    db = Database()
    email_service = EmailService()

    print('Case 1: Existing user')
    result = send_welcome_email(db, email_service, 1)
    if result.is_success():
        print('[OK] Email sent successfully')
    else:
        print(f'[ERR] Failed: {result.error}')
    print()

    print('Case 2: Non-existent user')
    result = send_welcome_email(db, email_service, 999)
    if result.is_success():
        print('[OK] Email sent successfully')
    else:
        print(f'[ERR] Failed: {result.error}')
    print()


def example_functional_composition() -> None:
    """Demonstrate functional effect composition."""
    print('=' * 70)
    print('Example 2: Functional Composition')
    print('=' * 70)
    print()

    db = Database()
    email_service = EmailService()

    print('Case 1: Existing user (functional style)')
    result = send_welcome_email_functional(db, email_service, 2)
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


def example_di_integration() -> None:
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
