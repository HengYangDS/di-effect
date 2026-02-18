"""Shared helpers for stdlib logging modules.

Responsibility: Provide internal helpers reused across logging modules so call sites stay consistent.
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
