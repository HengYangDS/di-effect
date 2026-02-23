"""Runner for the effect patterns example."""

# ============================================================================
# Imports
# ============================================================================

from examples.foundations._effect_patterns.demos import example_basic_composition
from examples.foundations._effect_patterns.demos import example_di_integration
from examples.foundations._effect_patterns.demos import example_functional_composition

# ============================================================================
# Public API
# ============================================================================


def run_effect_patterns_demo() -> None:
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
