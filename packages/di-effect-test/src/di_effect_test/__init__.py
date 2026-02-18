"""Testing utilities package.

Responsibility: Expose testing helpers and fixtures.
Usage: Import when writing di-effect tests.
Boundary: No runtime dependencies.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Module State
# ============================================================================

pytest_plugins = ['di_effect_test.fixtures']
