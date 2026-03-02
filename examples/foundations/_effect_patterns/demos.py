"""Demo routines for the effect patterns example."""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_core.injector.core import Injector
from di_effect_stdlib.logging.output import ConsoleOutput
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
    output = _output()
    output.section('Example 1: Basic Effect Composition')
    output.blank()

    db = Database()
    email_service = EmailService()

    output.section('Case 1: Existing user', char='-')
    result = send_welcome_email(db, email_service, 1)
    if result.is_success():
        output.info('Email sent successfully')
    else:
        output.info('Failed: {error}', error=result.error)
    output.blank()

    output.section('Case 2: Non-existent user', char='-')
    result = send_welcome_email(db, email_service, 999)
    if result.is_success():
        output.info('Email sent successfully')
    else:
        output.info('Failed: {error}', error=result.error)
    output.blank()


def example_functional_composition() -> None:
    """Demonstrate functional effect composition."""
    output = _output()
    output.section('Example 2: Functional Composition')
    output.blank()

    db = Database()
    email_service = EmailService()

    output.section('Case 1: Existing user (functional style)', char='-')
    result = send_welcome_email_functional(db, email_service, 2)
    if result.is_success():
        output.info('Email sent successfully')
    else:
        output.info('Failed: {error}', error=result.error)
    output.blank()

    output.section('Case 2: Non-existent user (functional style)', char='-')
    result = send_welcome_email_functional(db, email_service, 999)
    if result.is_success():
        output.info('Email sent successfully')
    else:
        output.info('Failed: {error}', error=result.error)
    output.blank()


def example_di_integration() -> None:
    """Demonstrate DI integration with effect composition."""
    output = _output()
    output.section('Example 3: DI Integration')
    output.blank()

    injector = Injector()
    injector.register(Database)
    injector.register(EmailService)
    injector.register(NotificationService)

    service = injector.resolve(NotificationService)

    output.info('Sending notification via DI service:')
    result = service.notify_user(1, 'Your account has been updated!')
    if result.is_success():
        output.info('Notification sent')
    else:
        output.info('Failed: {error}', error=result.error)
    output.blank()


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.effect_patterns')
