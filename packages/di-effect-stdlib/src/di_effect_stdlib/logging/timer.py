"""Timing helpers for structured logging.

Responsibility: Provide timing utilities backed by structured logging so call sites stay consistent.
Usage: Use as context manager or decorator to time operations.
Boundary: No time aggregation or metrics backend.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import Any
from typing import Callable
from typing import Optional

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.runtime.wrapping import wraps
from di_effect_stdlib.logging.core import BoundLogger
from di_effect_stdlib.logging.core import get_logger

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Timer',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.define
class Timer:
    """Context manager and decorator for measuring execution time.

    Automatically logs execution duration with high precision.

    Attributes:
        name (str): Human-readable timer name.
        logger (Optional[BoundLogger]): Logger used to emit timing events.
        log_level (str): Bound logger method used for emission.
        start_time (float): Monotonic start timestamp.
        duration (float): Most recent measured duration in seconds.

    Examples:
        # As context manager
        logger = get_logger(__name__)
        with Timer('database_query', logger):
            result = db.execute(query)

        # As decorator
        @Timer('api_call', logger)
        def fetch_data(symbol: str):
            return api.get(symbol)

        # Manual timing
        timer = Timer('operation', logger)
        timer.start()
        # ... do work ...
        timer.stop()  # Logs duration
    """

    name: str
    logger: Optional[BoundLogger] = None
    log_level: str = 'info'
    start_time: float = attrs.field(default=0.0, init=False, repr=False)
    duration: float = attrs.field(default=0.0, init=False, repr=False)

    def __attrs_post_init__(self) -> None:
        """Post-init hook to handle logger creation and normalization."""
        if self.logger is None:
            self.logger = get_logger(__name__)
        self.log_level = self.log_level.lower()

    def start(self) -> 'Timer':
        """Start the timer.

        Returns:
            Timer: Timer instance with a refreshed start timestamp.
        """
        self.start_time = time.perf_counter()
        return self

    def stop(self) -> float:
        """Stop the timer and log duration.

        Returns:
            float: Duration in seconds.
        """
        self.duration = time.perf_counter() - self.start_time

        log_method = getattr(self.logger, self.log_level)
        log_method(
            f'Timer: {self.name}', timer_name=self.name, duration_sec=round(self.duration, 6)
        )

        return self.duration

    def __enter__(self) -> 'Timer':
        """Enter the context manager and start timing.

        Returns:
            Timer: Timer instance used by the context manager.
        """
        return self.start()

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit the context manager and stop timing.

        Args:
            exc_type (Any): Exception type raised inside the context, if any.
            exc_val (Any): Exception value raised inside the context, if any.
            exc_tb (Any): Exception traceback raised inside the context, if any.
        """
        self.stop()

    def __call__(self, func: Callable[..., Any]) -> Callable[..., Any]:
        """Wrap a callable to time its execution.

        Args:
            func (Callable[..., Any]): Callable to wrap.

        Returns:
            Callable[..., Any]: Wrapped callable that logs execution duration.
        """

        @wraps(func, feature='stdlib.timer')
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            with self:
                return func(*args, **kwargs)

        return wrapper
