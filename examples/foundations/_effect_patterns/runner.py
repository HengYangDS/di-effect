"""Runner for the effect patterns example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.foundations._effect_patterns.demos import example_basic_composition
from examples.foundations._effect_patterns.demos import example_di_integration
from examples.foundations._effect_patterns.demos import example_functional_composition

# ============================================================================
# Public API
# ============================================================================


def run_effect_patterns_demo() -> None:
    """Run all effect composition examples."""
    output = ConsoleOutput('di-effect.examples.effect_patterns')
    output.blank()
    output.section('Effect Composition Examples')
    output.blank()

    example_basic_composition()
    example_functional_composition()
    example_di_integration()

    output.section('Key Takeaways')
    output.info('1. Effects compose naturally with map() and flat_map()')
    output.info('2. Errors propagate automatically through the chain')
    output.info('3. DI integrates seamlessly with effect composition')
    output.info('4. Functional style reduces boilerplate error checking')
