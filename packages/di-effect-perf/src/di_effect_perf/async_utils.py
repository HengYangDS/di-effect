"""Perf async helpers.

Responsibility: Share async helpers used by perf modules.
Usage: Use within perf and resilience utilities.
Boundary: Not a public API beyond perf modules.
"""

# ============================================================================
# Imports
# ============================================================================

import threading
import weakref
from typing import Any
from typing import Callable

from di_effect_core.concurrency.asyncio import get_event_loop_safe

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'get_loop_resource',
]

# ============================================================================
# Public API
# ============================================================================


def get_loop_resource(
    resources: 'weakref.WeakKeyDictionary',
    lock: threading.Lock,
    factory: Callable[[], Any],
) -> Any:
    """Get or create a loop-local resource stored in a WeakKeyDictionary.

    Args:
        resources (weakref.WeakKeyDictionary): Loop-keyed resource storage.
        lock (threading.Lock): Lock guarding shared resource access.
        factory (Callable[[], Any]): Factory used when the resource is missing.

    Returns:
        Any: Loop-local resource instance.
    """
    loop = get_event_loop_safe()
    with lock:
        resource = resources.get(loop)
        if resource is None:
            resource = factory()
            resources[loop] = resource
    return resource
