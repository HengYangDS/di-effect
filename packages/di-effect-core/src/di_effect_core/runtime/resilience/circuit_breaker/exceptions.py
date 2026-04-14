"""Circuit breaker exceptions.

Responsibility: Define circuit breaker error types.
Usage: Raise when the circuit breaker is open.
Boundary: No state or behavior.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CircuitBreakerOpenError',
]

# ============================================================================
# Public API
# ============================================================================


class CircuitBreakerOpenError(Exception):
    """Raised when the circuit breaker is open."""
