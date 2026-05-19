"""Mock assertion helpers shared by tests."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import Any
from unittest.mock import Mock

# ============================================================================
# Public API
# ============================================================================


def mock_call_positional_args(mock: Mock) -> tuple[Any, ...]:
    """Return the latest mock call's positional args on Python 3.7+."""
    return mock.call_args[0]


def mock_call_keyword_args(mock: Mock) -> Mapping[str, Any]:
    """Return the latest mock call's keyword args on Python 3.7+."""
    return mock.call_args[1]
