"""Core Effect composition patterns example.

Responsibility:
    Demonstrate basic, functional, and DI-integrated Effect composition.
Usage:
    Run with ``di-effect repo workflow examples --example examples.core.effects.effect_patterns``.
Boundary:
    Core Effect composition only; external IO and orchestration stay outside this example.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.core._effect_patterns.runner import run_effect_patterns_demo

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the example."""
    run_effect_patterns_demo()
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
