"""Shared example output helpers.

Responsibility: provide cached ConsoleOutput emitters for example modules.
Usage: call ``example_output(name)`` from examples that need a named emitter.
Boundary: output construction only; example workflow behavior stays with each example.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.cache import cache
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Public API
# ============================================================================


@cache
def example_output(name: str) -> ConsoleOutput:
    """Return a cached named example output emitter."""
    return ConsoleOutput(name)


def example_module_output(module_name: str) -> ConsoleOutput:
    """Return the canonical output emitter for an example module."""
    parts = module_name.split('.')
    try:
        example_parts = parts[parts.index('examples') + 1 :]
    except ValueError:
        example_parts = parts
    scope = next((part[1:] for part in example_parts if part.startswith('_')), example_parts[-1])
    return example_output(f'di-effect.examples.{scope}')
