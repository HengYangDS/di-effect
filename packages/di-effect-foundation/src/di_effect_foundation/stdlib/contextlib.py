"""Context manager helpers.

Responsibility: Provide contextlib utilities through the foundation surface.
Usage: Use for sync and async context manager helpers.
Boundary: No IO or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import asynccontextmanager  # noqa: F401
from contextlib import contextmanager  # noqa: F401
from contextlib import nullcontext  # noqa: F401
