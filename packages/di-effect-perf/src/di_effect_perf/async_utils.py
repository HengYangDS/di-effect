"""Async utilities for perf modules."""

import threading
import weakref
from typing import Any
from typing import Callable

from di_effect_core.async_utils import get_event_loop_safe

__all__ = [
    'get_loop_resource',
]


def get_loop_resource(
    resources: 'weakref.WeakKeyDictionary',
    lock: threading.Lock,
    factory: Callable[[], Any],
) -> Any:
    """Get or create a loop-local resource stored in a WeakKeyDictionary."""
    loop = get_event_loop_safe()
    with lock:
        resource = resources.get(loop)
        if resource is None:
            resource = factory()
            resources[loop] = resource
    return resource
