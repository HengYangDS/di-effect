"""Database-session awaitable helpers.

Responsibility: Normalize sync and async callback results behind one await helper.
Usage: Internal to database session lifecycle, leasing, and async scope modules.
Boundary: No session lifecycle or connection lease logic.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect

# ============================================================================
# Public API
# ============================================================================


async def maybe_await(value: object) -> object:
    """Await a value only when it is awaitable."""
    if inspect.isawaitable(value):
        return await value
    return value
