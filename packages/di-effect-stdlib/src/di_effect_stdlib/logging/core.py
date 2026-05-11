"""Core structured logging configuration helpers.

Responsibility: Configure structlog and expose logger access helpers so behavior stays consistent.
Usage: Use to configure and obtain structured loggers.
Boundary: No sink selection beyond configured backends.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from typing import Dict
from typing import List
from typing import Optional
from typing import TextIO
from typing import cast

from typing_extensions import Protocol

import di_effect_compat.runtime.attrs as attrs
from di_effect_stdlib.logging.backends.dependencies import logging_optional_dependency
from di_effect_stdlib.logging.backends.registry import DEPENDENCY_STRUCTLOG
from di_effect_stdlib.logging.runtime.levels import level_to_int
from di_effect_stdlib.logging.runtime.processors import Processor as LoggingProcessor
from di_effect_stdlib.logging.runtime.processors import StructlogProcessorModule
from di_effect_stdlib.logging.runtime.processors import build_default_processors

# ============================================================================
# Types and Constants
# ============================================================================

try:
    _structlog_typing = importlib.import_module('structlog.typing')
except ImportError:
    _structlog_typing = sys.modules.get('structlog.typing')
FilteringBoundLogger = (
    _structlog_typing.FilteringBoundLogger if _structlog_typing is not None else object
)
Processor = _structlog_typing.Processor if _structlog_typing is not None else LoggingProcessor
_STRUCTLOG = logging_optional_dependency(DEPENDENCY_STRUCTLOG)

# ============================================================================
# Protocols
# ============================================================================


class BoundLogger(Protocol):
    """Minimal structured logger protocol at the optional-dependency boundary."""

    def bind(self, **new_values: object) -> 'BoundLogger':
        """Return a logger with additional bound context."""
        ...

    def __getattr__(self, name: str) -> object:
        """Return a logging method or attribute exposed by the backend logger."""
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
    **kwargs: object,
) -> None:
    """Configure structlog globally (SSOT)."""
    structlog_mod = _STRUCTLOG.require('di_effect_stdlib.logging.core')

    if processors is None:
        processors = build_default_processors(
            cast(StructlogProcessorModule, structlog_mod),
            json_output,
            pretty,
            safe_encode_values,
        )

    # noinspection PyArgumentList
    structlog_mod.configure(
        processors=processors,
        wrapper_class=structlog_mod.make_filtering_bound_logger(level_to_int(log_level)),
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
    **kwargs: object,
) -> None:
    """Set default logging configuration for auto-configure."""
    _state.default_config = _LoggingDefaults(
        log_level=log_level,
        json_output=json_output,
        pretty=pretty,
        stream=stream,
        processors=processors,
        safe_encode_values=safe_encode_values,
        extra_kwargs=dict(kwargs),
    )
    _state.auto_configure = auto_configure


def set_auto_configure(enabled: bool) -> None:
    """Enable or disable auto-configuration for get_logger()."""
    _state.auto_configure = bool(enabled)


def configure_production(
    log_level: str = 'INFO', stream: TextIO = sys.stdout, safe_encode_values: bool = True
) -> None:
    """Configure logging for production."""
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
    """Configure logging for development."""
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
    **initial_context: object,
) -> BoundLogger:
    """Get a structlog bound logger."""
    # Auto-configure with defaults if not configured
    if not _state.configured:
        if auto_configure is None:
            auto_configure = _state.auto_configure
        if not auto_configure:
            raise RuntimeError('Logging not configured; call configure() first.')
        defaults = _state.default_config
        if defaults:
            configure(
                log_level=defaults.log_level,
                json_output=defaults.json_output,
                pretty=defaults.pretty,
                stream=defaults.stream,
                processors=defaults.processors,
                safe_encode_values=defaults.safe_encode_values,
                **defaults.extra_kwargs,
            )
        else:
            configure_production()

    structlog_mod = _STRUCTLOG.require('di_effect_stdlib.logging.core.get_logger')
    logger = cast(BoundLogger, structlog_mod.get_logger(name))

    # Bind initial context if provided
    if initial_context:
        logger = logger.bind(**initial_context)

    return logger


# ============================================================================
# Private Helpers
# ============================================================================


@attrs.mutable
class _LoggingDefaults:
    """Stored defaults for lazy logging configuration."""

    log_level: str = 'INFO'
    json_output: bool = True
    pretty: bool = False
    stream: TextIO = sys.stdout
    processors: Optional[List[LoggingProcessor]] = None
    safe_encode_values: bool = True
    extra_kwargs: Dict[str, object] = attrs.field(factory=dict)


@attrs.mutable
class _LoggingState:
    """Mutable logging configuration state owned by the core logging surface."""

    configured: bool = False
    auto_configure: bool = True
    default_config: Optional[_LoggingDefaults] = None


# ============================================================================
# Module State
# ============================================================================

_state = _LoggingState()
