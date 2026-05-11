"""Process and thread identity helpers for the stdlib logging package.

Responsibility: Resolve stable node, process, and thread identity for structured logging.
Usage: Import from logging processors that enrich event payloads.
Boundary: Identity lookup only; level translation lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import functools
import os
import platform
import threading
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


@functools.lru_cache(maxsize=1)
def get_node_name() -> str:
    """Return the network name of the current machine."""
    try:
        return platform.node() or 'unknown'
    except OSError:
        return 'unknown'


def get_process_id() -> int:
    """Return the current process identifier."""
    return os.getpid()


def get_thread_info() -> Tuple[int, str]:
    """Return the current thread identifier and name."""
    curr = threading.current_thread()
    return threading.get_ident(), curr.name
