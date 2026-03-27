"""Processor helpers for structured logging.

Responsibility: Provide structlog processors and helpers so call sites stay consistent.
Usage: Use to enrich structured log records.
Boundary: No logger configuration side effects.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Callable
from typing import List

from di_effect_core.serde.core import safe_encode
from di_effect_stdlib.context import get_context_value
from di_effect_stdlib.logging._shared import _get_current_pid
from di_effect_stdlib.logging._shared import _get_node_name
from di_effect_stdlib.logging._shared import _get_thread_info

# ============================================================================
# Dependency Guard
# ============================================================================

Processor = Callable[..., Any]

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'add_system_metadata',
    'add_timestamp',
    'add_logger_name',
    'safe_encode_event_dict',
]

# ============================================================================
# Public API
# ============================================================================


def add_system_metadata(_logger: Any, _method_name: str, event_dict: dict) -> dict:
    """Add system metadata to every log entry.

    Args:
        _logger (Any): Structlog logger instance (unused).
        _method_name (str): Structlog method name (unused).
        event_dict (dict): Event dictionary to enrich.

    Returns:
        dict: Updated event dictionary with system metadata.

    Notes:
        Adds node/pid/tid/thread and optional correlation_id.
    """
    tid, thread_name = _get_thread_info()
    correlation_id = get_context_value('correlation_id')

    event_dict['node'] = _get_node_name()
    event_dict['pid'] = _get_current_pid()
    event_dict['tid'] = tid
    event_dict['thread'] = thread_name

    if correlation_id is not None:
        event_dict['correlation_id'] = correlation_id

    return event_dict


def add_timestamp(_logger: Any, _method_name: str, event_dict: dict) -> dict:
    """Add an ISO 8601 UTC timestamp to the event dictionary.

    Args:
        _logger (Any): Structlog logger instance (unused).
        _method_name (str): Structlog method name (unused).
        event_dict (dict): Event dictionary to enrich.

    Returns:
        dict: Updated event dictionary with a timestamp.
    """
    event_dict['timestamp'] = datetime.now(timezone.utc).isoformat()
    return event_dict


def add_logger_name(_logger: Any, _method_name: str, event_dict: dict) -> dict:
    """Add logger name to the event dictionary.

    Args:
        _logger (Any): Structlog logger instance (unused).
        _method_name (str): Structlog method name (unused).
        event_dict (dict): Event dictionary to enrich.

    Returns:
        dict: Updated event dictionary with logger name when available.

    Notes:
        Structlog doesn't include logger name by default.
    """
    record = event_dict.get('_record')
    if record:
        event_dict['logger'] = record.name
    return event_dict


def safe_encode_event_dict(_logger: Any, _method_name: str, event_dict: dict) -> dict:
    """Safely encode event values for JSON output.

    Args:
        _logger (Any): Structlog logger instance (unused).
        _method_name (str): Structlog method name (unused).
        event_dict (dict): Event dictionary to encode.

    Returns:
        dict: Encoded event dictionary.
    """
    encoded = {}
    for key, value in event_dict.items():
        if key.startswith('_'):
            encoded[key] = value
        else:
            encoded[key] = safe_encode(value)
    return encoded


# ============================================================================
# Private Helpers
# ============================================================================


def _build_default_processors(
    structlog_mod: Any, json_output: bool, pretty: bool, safe_encode_values: bool
) -> List[Processor]:
    """Build default processor chain.

    Args:
        structlog_mod (Any): Input structlog mod.
        json_output (bool): Input json output.
        pretty (bool): Input pretty.
        safe_encode_values (bool): Input safe encode values.

    Returns:
        List[Processor]: Ordered list of structlog processors.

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
        processors.append(structlog_mod.dev.ConsoleRenderer(colors=True))

    return processors
