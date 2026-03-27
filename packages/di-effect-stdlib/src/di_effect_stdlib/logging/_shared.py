"""Shared helpers for stdlib logging modules.

Responsibility: Internal helpers shared across stdlib logging modules.
Usage: Internal only; import from sibling modules.
Boundary: No public API.
"""

# ============================================================================
# Imports
# ============================================================================

import functools
import logging as stdlib_logging
import os
import platform
import threading
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _level_to_int(level: str) -> int:
    """Convert string level to integer.

    Args:
        level (str): Logging level name.

    Returns:
        int: Numeric logging level value.
    """
    return getattr(stdlib_logging, level.upper(), stdlib_logging.INFO)


@functools.lru_cache(maxsize=1)
def _get_node_name() -> str:
    """Get the network name of the current machine.

    Returns:
        str: Host node name, or ``unknown`` when unavailable.
    """
    try:
        return platform.node() or 'unknown'
    except OSError:
        return 'unknown'


def _get_current_pid() -> int:
    """Get the process ID of the current process.

    Returns:
        int: Current process identifier.
    """
    return os.getpid()


def _get_thread_info() -> Tuple[int, str]:
    """Get the identification and name of the current thread.

    Returns:
        Tuple[int, str]: Current thread identifier and thread name.
    """
    curr = threading.current_thread()
    return threading.get_ident(), curr.name
