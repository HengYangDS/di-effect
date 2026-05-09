"""Processor helpers for structured logging.

Responsibility: Provide structlog processors and helpers so call sites stay consistent.
Usage: Use to enrich structured log records.
Boundary: No logger configuration side effects.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Callable
from typing import List

from typing_extensions import Protocol

from di_effect_core.serde.core import safe_encode
from di_effect_stdlib.logging.runtime.identity import get_node_name
from di_effect_stdlib.logging.runtime.identity import get_process_id
from di_effect_stdlib.logging.runtime.identity import get_thread_info
from di_effect_stdlib.runtime.context import get_context_value
from di_effect_stdlib.runtime.time import utc_now_iso

# ============================================================================
# Types and Constants
# ============================================================================

Processor = Callable[..., object]

# ============================================================================
# Definition Support
# ============================================================================


class _StructlogContextvarsModule(Protocol):
    """Minimal structlog contextvars processor surface."""

    merge_contextvars: Processor


class _StructlogProcessorsModule(Protocol):
    """Minimal structlog processors surface."""

    add_log_level: Processor
    format_exc_info: Processor
    StackInfoRenderer: Callable[[], Processor]
    JSONRenderer: Callable[..., Processor]


class _StructlogDevModule(Protocol):
    """Minimal structlog development renderer surface."""

    ConsoleRenderer: Callable[..., Processor]


# ============================================================================
# Protocols
# ============================================================================


class StructlogProcessorModule(Protocol):
    """Minimal structlog module surface needed to build processors."""

    contextvars: _StructlogContextvarsModule
    processors: _StructlogProcessorsModule
    dev: _StructlogDevModule


# ============================================================================
# Public API
# ============================================================================


def add_system_metadata(_logger: object, _method_name: str, event_dict: dict) -> dict:
    """Add system metadata to every log entry."""
    tid, thread_name = get_thread_info()
    correlation_id = get_context_value('correlation_id')

    event_dict['node'] = get_node_name()
    event_dict['pid'] = get_process_id()
    event_dict['tid'] = tid
    event_dict['thread'] = thread_name

    if correlation_id is not None:
        event_dict['correlation_id'] = correlation_id

    return event_dict


def add_timestamp(_logger: object, _method_name: str, event_dict: dict) -> dict:
    """Add an ISO 8601 UTC timestamp to the event dictionary."""
    event_dict['timestamp'] = utc_now_iso()
    return event_dict


def add_logger_name(_logger: object, _method_name: str, event_dict: dict) -> dict:
    """Add logger name to the event dictionary."""
    record = event_dict.get('_record')
    if record:
        event_dict['logger'] = record.name
    return event_dict


def safe_encode_event_dict(_logger: object, _method_name: str, event_dict: dict) -> dict:
    """Safely encode event values for JSON output."""
    encoded = {}
    for key, value in event_dict.items():
        if key.startswith('_'):
            encoded[key] = value
        else:
            encoded[key] = safe_encode(value)
    return encoded


def build_default_processors(
    structlog_mod: StructlogProcessorModule,
    json_output: bool,
    pretty: bool,
    safe_encode_values: bool,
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
        processors.append(structlog_mod.dev.ConsoleRenderer(colors=True))

    return processors
