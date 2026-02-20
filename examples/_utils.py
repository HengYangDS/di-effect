"""Shared utilities for examples.

Common formatting and helper functions for all examples.
"""

from typing import Callable
from typing import TypeVar

T = TypeVar('T')

# ============================================================================
# Output Formatting
# ============================================================================

DIVIDER = '=' * 70


def print_header(title: str) -> None:
    """Print example header."""
    print(DIVIDER)
    print(title)
    print(DIVIDER)
    print()


def print_footer(success_msg: str = '[OK] Example completed') -> None:
    """Print example footer."""
    print()
    print(DIVIDER)
    print(success_msg)
    print(DIVIDER)


def print_section(title: str) -> None:
    """Print section title."""
    print(title)
    print()


def print_key_points(points: list[str], next_step: str = '') -> None:
    """Print key contract points."""
    print()
    print('Key Contract Points:')
    for point in points:
        print(f'  - {point}')

    if next_step:
        print()
        print(f'Next: {next_step}')
    print(DIVIDER)


# ============================================================================
# Example Runner
# ============================================================================


def run_example(
    title: str,
    demo_func: Callable[[], None],
    key_points: list[str],
    next_step: str = '',
    success_msg: str = '[OK] Example completed',
) -> None:
    """Run an example with standard formatting.

    Args:
        title: Example title
        demo_func: Function to run the demo
        key_points: List of key points to display
        next_step: Optional next step suggestion
        success_msg: Success message
    """
    print_header(title)
    demo_func()
    print()
    print(DIVIDER)
    print(success_msg)
    print(DIVIDER)
    print_key_points(key_points, next_step)
