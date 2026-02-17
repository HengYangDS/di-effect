"""Circuit breaker pattern implementation.

Prevents cascading failures by failing fast when error threshold exceeded.

Example:
    >>> breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60.0)
    >>> @breaker.protect
    ... @fx.effect
    ... async def fetch_data(url: str, *, http_client):
    ...     return await http_client.get(url)
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import Callable
from typing import Optional
from typing import Type

from di_effect_core.wrapping import wraps_async_or_sync

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CircuitBreaker',
    'CircuitBreakerOpenError',
    'CircuitBreakerState',
]

# ============================================================================
# Types and Constants
# ============================================================================

_OPEN_ERROR_MESSAGE = 'Circuit breaker is OPEN'

# ============================================================================
# Exceptions
# ============================================================================


class CircuitBreakerOpenError(Exception):
    """Raised when the circuit breaker is open."""


# ============================================================================
# Public API
# ============================================================================


# Circuit breaker states


class CircuitBreakerState:
    """Circuit breaker states."""

    CLOSED = 'closed'  # Normal operation
    OPEN = 'open'  # Reject all requests
    HALF_OPEN = 'half_open'  # Testing if service recovered


# Circuit breaker


class CircuitBreaker:
    """Circuit breaker pattern implementation.

    Prevents cascading failures by failing fast when error threshold exceeded.

    States:
        - CLOSED: Normal operation, track failures
        - OPEN: Reject all requests, wait for timeout
        - HALF_OPEN: Allow test request to check recovery

    Example:
        >>> breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60.0)
        >>> @breaker.protect
        ... @fx.effect
        ... async def fetch_data(url: str, *, http_client):
        ...     return await http_client.get(url)
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception,
    ):
        """Initialize circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            recovery_timeout: Seconds to wait before half-open state
            expected_exception: Exception type to track
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception

        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None

    def _should_allow_request(self) -> bool:
        """Check if request should be allowed.

        Returns:
            True if request allowed, False if circuit open
        """
        if self.state == CircuitBreakerState.CLOSED:
            return True

        if self.state == CircuitBreakerState.OPEN:
            # Check if recovery timeout elapsed
            if self.last_failure_time is None:
                return False

            elapsed = time.monotonic() - self.last_failure_time
            if elapsed >= self.recovery_timeout:
                self.state = CircuitBreakerState.HALF_OPEN
                return True
            return False

        # HALF_OPEN: allow one test request
        return True

    def _record_success(self) -> None:
        """Record successful request."""
        self.failure_count = 0
        self.state = CircuitBreakerState.CLOSED

    def _record_failure(self) -> None:
        """Record failed request."""
        self.failure_count += 1
        self.last_failure_time = time.monotonic()

        if self.failure_count >= self.failure_threshold:
            self.state = CircuitBreakerState.OPEN

    def _ensure_request_allowed(self) -> None:
        if not self._should_allow_request():
            raise CircuitBreakerOpenError(_OPEN_ERROR_MESSAGE)

    def protect(self, func: Callable) -> Callable:
        """Protect function with circuit breaker.

        Args:
            func: Function to protect

        Returns:
            Protected function
        """

        async def async_handler(*args, **kwargs):
            self._ensure_request_allowed()

            try:
                result = await func(*args, **kwargs)
                self._record_success()
                return result
            except self.expected_exception:
                self._record_failure()
                raise

        def sync_handler(*args, **kwargs):
            self._ensure_request_allowed()

            try:
                result = func(*args, **kwargs)
                self._record_success()
                return result
            except self.expected_exception:
                self._record_failure()
                raise

        return wraps_async_or_sync(
            func,
            async_handler=async_handler,
            sync_handler=sync_handler,
            feature='perf.circuit_breaker',
        )
