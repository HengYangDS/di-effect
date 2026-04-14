"""Circuit breaker pattern implementation.

Responsibility: Protect operations by failing fast on repeated errors.
Usage: Use when guarding calls to unstable dependencies.
Boundary: No retry or timeout logic.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import Callable
from typing import Optional
from typing import Type

from di_effect_core.runtime.wrapping import wraps_async_or_sync
from di_effect_core.runtime.resilience.circuit_breaker.exceptions import CircuitBreakerOpenError
from di_effect_core.runtime.resilience.circuit_breaker.state import CircuitBreakerState

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CircuitBreaker',
]

# ============================================================================
# Types and Constants
# ============================================================================

_OPEN_ERROR_MESSAGE = 'Circuit breaker is OPEN'

# ============================================================================
# Public API
# ============================================================================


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
            failure_threshold (int): Number of failures before opening the circuit.
            recovery_timeout (float): Seconds to wait before entering half-open state.
            expected_exception (Type[Exception]): Exception type to track.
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
            bool: True if the request is allowed, False if the circuit is open.
        """
        if self.state == CircuitBreakerState.CLOSED:
            return True

        if self.state == CircuitBreakerState.OPEN:
            if self.last_failure_time is None:
                return False

            elapsed = time.monotonic() - self.last_failure_time
            if elapsed >= self.recovery_timeout:
                self.state = CircuitBreakerState.HALF_OPEN
                return True
            return False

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
        """Ensure request allowed.

        Raises:
            CircuitBreakerOpenError: If the circuit is open and the request must be rejected.
        """
        if not self._should_allow_request():
            raise CircuitBreakerOpenError(_OPEN_ERROR_MESSAGE)

    def protect(self, func: Callable) -> Callable:
        """Protect function with circuit breaker.

        Args:
            func (Callable): Function to protect.

        Returns:
            Callable: Protected function wrapped with circuit-breaker checks.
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
