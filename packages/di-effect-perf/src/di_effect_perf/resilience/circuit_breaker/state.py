"""Circuit breaker state definitions.

Responsibility: Provide the stable circuit breaker state names.
Usage: Compare against breaker.state for transitions.
Boundary: No lifecycle or timing logic.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CircuitBreakerState',
]

# ============================================================================
# Public API
# ============================================================================


class CircuitBreakerState:
    """Circuit breaker states.

    Attributes:
        CLOSED: Normal operating state that permits requests.
        OPEN: Rejection state that blocks requests after failures.
        HALF_OPEN: Probe state that tests whether the service recovered.
    """

    CLOSED = 'closed'  # Normal operation
    OPEN = 'open'  # Reject all requests
    HALF_OPEN = 'half_open'  # Testing if service recovered
