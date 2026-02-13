"""Structured logging with structlog as the single source of truth.

This module provides high-fidelity logging capabilities using structlog,
optimized for quantitative trading systems and distributed environments.

Design Principles:
    - SSOT: structlog is the only logging implementation
    - Zero stdlib logging.Formatter: All formatting via structlog processors
    - Context binding: Automatic metadata enrichment via contextvars
    - Performance: Lazy evaluation and efficient JSON rendering

Architecture:
    structlog.BoundLogger → Processors → JSONRenderer/ConsoleRenderer

Examples:
    # Basic usage
    logger = get_logger(__name__)
    logger.info('Trade executed', symbol='AAPL', quantity=100)

    # Context binding
    logger = logger.bind(user_id=123, session='abc')
    logger.info('User action')  # Includes user_id and session

    # Timer context manager
    with Timer('api_call', logger):
        result = api.fetch_data()

"""

# ============================================================================
# Imports
# ============================================================================

import functools
import json
import logging as stdlib_logging
import os
import platform
import sys
import threading
import time
from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Callable
from typing import List
from typing import Optional
from typing import TextIO
from typing import Tuple

from typing_extensions import TypeAlias

import di_effect_compat.attrs as attrs
from di_effect_core.optional import optional
from di_effect_core.serde import safe_encode
from di_effect_core.wrapping import wraps
from di_effect_stdlib.context import get_context_value

# Type definitions for structlog (runtime optional).
try:
    from structlog.typing import FilteringBoundLogger  # type: ignore[import]
    from structlog.typing import Processor  # type: ignore[import]
except ImportError:
    FilteringBoundLogger = Any  # type: ignore[misc,assignment]
    Processor = Callable[..., Any]  # type: ignore[misc,assignment]

# ============================================================================
# Public API
# ============================================================================

__all__ = [
    # Core functions
    'configure',
    'get_logger',
    'reset_defaults',
    # Utilities
    'Timer',
    # Configuration presets
    'configure_production',
    'configure_development',
    # Structlog type aliases
]

# ============================================================================
# Type Aliases
# ============================================================================

BoundLogger: TypeAlias = FilteringBoundLogger

# ============================================================================
# Custom Processors
# ============================================================================


def add_system_metadata(
    _logger: Any, _method_name: str, event_dict: dict
) -> dict:
    """Add system metadata to every log entry.

    Enriches logs with:
    - node: Node/host name
    - pid: Process ID
    - tid: Thread ID
    - thread: Thread name
    - correlation_id: From context (if available)
    """
    tid, thread_name = _get_thread_info()
    correlation_id = get_context_value('correlation_id')

    event_dict['node'] = _state.node
    event_dict['pid'] = _state.pid
    event_dict['tid'] = tid
    event_dict['thread'] = thread_name

    if correlation_id is not None:
        event_dict['correlation_id'] = correlation_id

    return event_dict


def add_timestamp(
    _logger: Any, _method_name: str, event_dict: dict
) -> dict:
    """Add an ISO 8601 UTC timestamp using timezone-aware datetime."""
    event_dict['timestamp'] = datetime.now(timezone.utc).isoformat()
    return event_dict


def add_logger_name(
    _logger: Any, _method_name: str, event_dict: dict
) -> dict:
    """Add logger name to event dict.

    structlog doesn't include logger name by default, add it explicitly.
    """
    record = event_dict.get('_record')
    if record:
        event_dict['logger'] = record.name
    return event_dict


def safe_encode_event_dict(
    _logger: Any, _method_name: str, event_dict: dict
) -> dict:
    """Safely encode event values for JSON output."""
    encoded = {}
    for key, value in event_dict.items():
        if key.startswith('_'):
            encoded[key] = value
        else:
            encoded[key] = safe_encode(value)
    return encoded


# ============================================================================
# Configuration
# ============================================================================


def configure(
    log_level: str = 'INFO',
    json_output: bool = True,
    pretty: bool = False,
    stream: TextIO = sys.stdout,
    processors: Optional[List[Processor]] = None,
    safe_encode_values: bool = True,
    **kwargs: Any
) -> None:
    """Configure structlog globally (SSOT).

    Args:
        log_level: Logging level ('DEBUG', 'INFO', 'WARNING', 'ERROR')
        json_output: Use JSON renderer (True) or console renderer (False)
        pretty: Pretty-print JSON (only if json_output=True)
        stream: Output stream (default: stdout)
        processors: Custom processor list (overrides defaults)
        safe_encode_values: Encode event values via core safe_encode.
        **kwargs: Additional arguments passed to structlog.configure()

    Examples:
        # Production (JSON, compact)
        configure(log_level='INFO', json_output=True, pretty=False)

        # Development (colored console)
        configure(log_level='DEBUG', json_output=False)

        # Custom processors
        configure(processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ])

    """
    structlog_mod = _STRUCTLOG.require('di_effect_stdlib.logging')

    if processors is None:
        processors = _build_default_processors(structlog_mod, json_output, pretty, safe_encode_values)

    # noinspection PyArgumentList
    structlog_mod.configure(
        processors=processors,
        wrapper_class=structlog_mod.make_filtering_bound_logger(_level_to_int(log_level)),
        context_class=dict,
        logger_factory=structlog_mod.PrintLoggerFactory(file=stream),
        cache_logger_on_first_use=True,
        **kwargs  # type: ignore[arg-type]
    )

    _state.configured = True


def configure_production(
    log_level: str = 'INFO',
    stream: TextIO = sys.stdout,
    safe_encode_values: bool = True
) -> None:
    """Configure for production: JSON output, compact, UTC timestamps.

    Examples:
        configure_production(log_level='WARNING', safe_encode_values=True)

    """
    configure(
        log_level=log_level,
        json_output=True,
        pretty=False,
        stream=stream,
        safe_encode_values=safe_encode_values
    )


def configure_development(
    log_level: str = 'DEBUG',
    stream: TextIO = sys.stdout,
    safe_encode_values: bool = True
) -> None:
    """Configure for development: colored console output, verbose.

    Examples:
        configure_development()

    """
    configure(
        log_level=log_level,
        json_output=False,
        stream=stream,
        safe_encode_values=safe_encode_values
    )


def reset_defaults() -> None:
    """Reset structlog to default configuration.

    Useful for testing or reconfiguration.
    """
    structlog_mod = _STRUCTLOG.require('di_effect_stdlib.logging.reset_defaults')
    structlog_mod.reset_defaults()
    _state.configured = False


# ============================================================================
# Logger Factory
# ============================================================================


def get_logger(name: Optional[str] = None, **initial_context: Any) -> BoundLogger:
    """Get a structlog bound logger.

    Args:
        name: Logger name (usually __name__)
        **initial_context: Initial context to bind

    Example:
        >>> log = get_logger(__name__, service='trading')
        >>> log.info('Trade executed', symbol='AAPL')

    """
    # Auto-configure with defaults if not configured
    if not _state.configured:
        configure_production()

    structlog_mod = _STRUCTLOG.require('di_effect_stdlib.logging.get_logger')
    logger = structlog_mod.get_logger(name)

    # Bind initial context if provided
    if initial_context:
        logger = logger.bind(**initial_context)

    return logger


# ============================================================================
# Timer Utility
# ============================================================================


@attrs.define
class Timer:
    """Context manager and decorator for measuring execution time.

    Automatically logs execution duration with high precision.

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
        """Start the timer."""
        self.start_time = time.perf_counter()
        return self

    def stop(self) -> float:
        """Stop the timer and log duration.

        Returns:
            Duration in seconds

        """
        self.duration = time.perf_counter() - self.start_time

        log_method = getattr(self.logger, self.log_level)
        log_method(
            f'Timer: {self.name}',
            timer_name=self.name,
            duration_sec=round(self.duration, 6)
        )

        return self.duration

    def __enter__(self) -> 'Timer':
        return self.start()

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.stop()

    def __call__(self, func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func, feature='stdlib.timer')
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            with self:
                return func(*args, **kwargs)

        return wrapper


# ============================================================================
# Private Helpers
# ============================================================================


def _build_default_processors(
    structlog_mod: Any,
    json_output: bool,
    pretty: bool,
    safe_encode_values: bool
) -> List[Processor]:
    """Build default processor chain.

    Processor order matters:
    1. merge_contextvars: Merge contextvars into event_dict
    2. add_log_level: Add 'level' field
    3. add_logger_name: Add 'logger' field
    4. add_system_metadata: Add node/pid/tid/correlation_id
    5. TimeStamper: Add ISO 8601 timestamp
    6. StackInfoRenderer: Format stack traces
    7. format_exc_info: Format exception info
    8. Renderer: JSON or Console
    """
    processors: List[Processor] = [
        structlog_mod.contextvars.merge_contextvars,
        structlog_mod.processors.add_log_level,
        add_logger_name,
        add_system_metadata,
        add_timestamp,
        structlog_mod.processors.StackInfoRenderer(),
        structlog_mod.processors.format_exc_info,
    ]

    if safe_encode_values:
        processors.append(safe_encode_event_dict)

    # Renderer (final processor)
    if json_output:
        if pretty:
            processors.append(
                structlog_mod.processors.JSONRenderer(
                    serializer=lambda obj, **kw: json.dumps(obj, indent=2, **kw)
                )
            )
        else:
            processors.append(structlog_mod.processors.JSONRenderer())
    else:
        # Development-friendly colored console output
        processors.append(
            structlog_mod.dev.ConsoleRenderer(colors=True)
        )

    return processors


def _level_to_int(level: str) -> int:
    """Convert string level to integer."""
    return getattr(stdlib_logging, level.upper(), stdlib_logging.INFO)


@functools.lru_cache(maxsize=1)
def _get_node_name() -> str:
    """Get the network name of the current machine."""
    try:
        return platform.node() or 'unknown'
    except OSError:
        return 'unknown'


def _get_current_pid() -> int:
    """Get the process ID of the current process."""
    return os.getpid()


def _get_thread_info() -> Tuple[int, str]:
    """Get the identification and name of the current thread."""
    curr = threading.current_thread()
    return threading.get_ident(), curr.name


@attrs.define
class _LoggingState:
    """Encapsulated logging configuration state.

    Benefits:
    - Easier to test (can reset state between tests)
    - Clear ownership of mutable state
    - Single source of truth for logging configuration
    """
    configured: bool = False
    node: str = attrs.field(factory=_get_node_name)
    pid: int = attrs.field(factory=_get_current_pid)


# ============================================================================
# Module State
# ============================================================================

_STRUCTLOG = optional('structlog')
_state = _LoggingState()
