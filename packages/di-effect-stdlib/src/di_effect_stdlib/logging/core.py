"""Core structured logging configuration helpers.

Responsibility: Configure structlog and expose logger access helpers so behavior stays consistent.
Usage: Use to configure and obtain structured loggers.
Boundary: No sink selection beyond configured backends.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import List
from typing import Optional
from typing import TextIO
from typing import cast

from typing_extensions import Protocol

from di_effect_core.optional.core import optional
from di_effect_stdlib.logging._shared import _level_to_int
from di_effect_stdlib.logging._state import _state
from di_effect_stdlib.logging.processors import Processor as LoggingProcessor
from di_effect_stdlib.logging.processors import _build_default_processors

# ============================================================================
# Dependency Guard
# ============================================================================

_STRUCTLOG = optional('structlog')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BoundLogger',
    'FilteringBoundLogger',
    'Processor',
    'configure',
    'configure_defaults',
    'get_logger',
    'reset_defaults',
    'configure_production',
    'configure_development',
    'set_auto_configure',
]

# ============================================================================
# Types and Constants
# ============================================================================

try:
    _structlog_typing = cast(
        Any,
        __import__('structlog.typing', fromlist=['FilteringBoundLogger', 'Processor']),
    )
    FilteringBoundLogger = _structlog_typing.FilteringBoundLogger
    Processor = _structlog_typing.Processor
except ImportError:
    FilteringBoundLogger = Any
    Processor = LoggingProcessor


class BoundLogger(Protocol):
    """Minimal structured logger protocol at the optional-dependency boundary."""

    def bind(self, **new_values: Any) -> 'BoundLogger':
        """Return a logger with additional bound context.

        Args:
            **new_values (Any): Context values to bind to the logger.

        Returns:
            BoundLogger: Logger carrying the additional context.
        """
        ...

    def __getattr__(self, name: str) -> Any:
        """Return a logging method or attribute exposed by the backend logger.

        Args:
            name (str): Attribute name requested from the logger.

        Returns:
            Any: Backend logger attribute or bound logging method.
        """
        ...


# ============================================================================
# Public API
# ============================================================================


def configure(
    log_level: str = 'INFO',
    json_output: bool = True,
    pretty: bool = False,
    stream: TextIO = sys.stdout,
    processors: Optional[List[LoggingProcessor]] = None,
    safe_encode_values: bool = True,
    **kwargs: Any,
) -> None:
    """Configure structlog globally (SSOT).

    Args:
        log_level (str): Logging level ('DEBUG', 'INFO', 'WARNING', 'ERROR')
        json_output (bool): Use JSON renderer (True) or console renderer (False)
        pretty (bool): Pretty-print JSON (only if json_output=True)
        stream (TextIO): Output stream (default: stdout)
        processors (Optional[List[LoggingProcessor]]): Custom processor list (overrides defaults)
        safe_encode_values (bool): Encode event values via core safe_encode.
        **kwargs (Any): Additional arguments passed to structlog.configure()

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
    structlog_mod = _STRUCTLOG.require('di_effect_stdlib.logging.core')

    if processors is None:
        processors = _build_default_processors(
            structlog_mod, json_output, pretty, safe_encode_values
        )

    # noinspection PyArgumentList
    structlog_mod.configure(
        processors=processors,
        wrapper_class=structlog_mod.make_filtering_bound_logger(_level_to_int(log_level)),
        context_class=dict,
        logger_factory=structlog_mod.PrintLoggerFactory(file=stream),
        cache_logger_on_first_use=True,
        **kwargs,
    )

    _state.configured = True


def configure_defaults(
    log_level: str = 'INFO',
    json_output: bool = True,
    pretty: bool = False,
    stream: TextIO = sys.stdout,
    processors: Optional[List[LoggingProcessor]] = None,
    safe_encode_values: bool = True,
    *,
    auto_configure: bool = True,
    **kwargs: Any,
) -> None:
    """Set default logging configuration for auto-configure.

    Args:
        log_level (str): Logging level ('DEBUG', 'INFO', 'WARNING', 'ERROR')
        json_output (bool): Use JSON renderer (True) or console renderer (False)
        pretty (bool): Pretty-print JSON (only if json_output=True)
        stream (TextIO): Output stream (default: stdout)
        processors (Optional[List[LoggingProcessor]]): Custom processor list (overrides defaults)
        safe_encode_values (bool): Encode event values via core safe_encode.
        auto_configure (bool): Whether get_logger should auto-configure.
        **kwargs (Any): Additional arguments passed to structlog.configure().
    """
    _state.default_config = dict(
        log_level=log_level,
        json_output=json_output,
        pretty=pretty,
        stream=stream,
        processors=processors,
        safe_encode_values=safe_encode_values,
        **kwargs,
    )
    _state.auto_configure = auto_configure


def set_auto_configure(enabled: bool) -> None:
    """Enable or disable auto-configuration for get_logger().

    Args:
        enabled (bool): Input enabled.
    """
    _state.auto_configure = bool(enabled)


def configure_production(
    log_level: str = 'INFO', stream: TextIO = sys.stdout, safe_encode_values: bool = True
) -> None:
    """Configure logging for production.

    Args:
        log_level (str): Minimum log level.
        stream (TextIO): Output stream for log events.
        safe_encode_values (bool): Whether to JSON-encode values safely.

    Examples:
        configure_production(log_level='WARNING', safe_encode_values=True)
    """
    configure(
        log_level=log_level,
        json_output=True,
        pretty=False,
        stream=stream,
        safe_encode_values=safe_encode_values,
    )


def configure_development(
    log_level: str = 'DEBUG', stream: TextIO = sys.stdout, safe_encode_values: bool = True
) -> None:
    """Configure logging for development.

    Args:
        log_level (str): Minimum log level.
        stream (TextIO): Output stream for log events.
        safe_encode_values (bool): Whether to JSON-encode values safely.

    Examples:
        configure_development()
    """
    configure(
        log_level=log_level, json_output=False, stream=stream, safe_encode_values=safe_encode_values
    )


def reset_defaults() -> None:
    """Reset structlog to default configuration.

    Useful for testing or reconfiguration.
    """
    structlog_mod = _STRUCTLOG.require('di_effect_stdlib.logging.core.reset_defaults')
    structlog_mod.reset_defaults()
    _state.configured = False
    _state.auto_configure = True
    _state.default_config = None


def get_logger(
    name: Optional[str] = None,
    *,
    auto_configure: Optional[bool] = None,
    **initial_context: Any,
) -> BoundLogger:
    """Get a structlog bound logger.

    Args:
        name (Optional[str]): Logger name (usually __name__)
        auto_configure (Optional[bool]): Override auto-configure behavior for this call.
        **initial_context (Any): Initial context to bind

    Returns:
        BoundLogger: Bound structlog logger.

    Raises:
        RuntimeError: If logging is not configured and auto-configure is disabled.

    Example:
        >>> log = get_logger(__name__, service='trading')
        >>> log.info('Trade executed', symbol='AAPL')
    """
    # Auto-configure with defaults if not configured
    if not _state.configured:
        if auto_configure is None:
            auto_configure = _state.auto_configure
        if not auto_configure:
            raise RuntimeError('Logging not configured; call configure() first.')
        if _state.default_config:
            configure(**dict(_state.default_config))
        else:
            configure_production()

    structlog_mod = _STRUCTLOG.require('di_effect_stdlib.logging.core.get_logger')
    logger = cast(BoundLogger, structlog_mod.get_logger(name))

    # Bind initial context if provided
    if initial_context:
        logger = logger.bind(**initial_context)

    return logger
