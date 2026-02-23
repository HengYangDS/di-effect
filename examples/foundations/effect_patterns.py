"""Effect Composition Example.

Demonstrates how to compose effects for functional error handling.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.foundations._effect_patterns.demos import example_basic_composition
from examples.foundations._effect_patterns.demos import example_di_integration
from examples.foundations._effect_patterns.demos import example_functional_composition
from examples.foundations._effect_patterns.effects import get_user_email
from examples.foundations._effect_patterns.effects import send_welcome_email
from examples.foundations._effect_patterns.effects import send_welcome_email_functional
from examples.foundations._effect_patterns.runner import run_effect_patterns_demo
from examples.foundations._effect_patterns.services import Database
from examples.foundations._effect_patterns.services import EmailService
from examples.foundations._effect_patterns.services import NotificationService

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Database',
    'EmailService',
    'NotificationService',
    'example_basic_composition',
    'example_di_integration',
    'example_functional_composition',
    'get_user_email',
    'run_effect_patterns_demo',
    'send_welcome_email',
    'send_welcome_email_functional',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run all effect composition examples."""
    run_effect_patterns_demo()


if __name__ == '__main__':
    main()
