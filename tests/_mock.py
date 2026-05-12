"""Mock assertion helpers shared by tests."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Tuple
from unittest.mock import Mock

# ============================================================================
# Public API
# ============================================================================


def mock_call_positional_args(mock: Mock) -> Tuple[Any, ...]:
    """Return the latest mock call's positional args on Python 3.7+."""
    return mock.call_args[0]


def mock_call_keyword_args(mock: Mock) -> Mapping[str, Any]:
    """Return the latest mock call's keyword args on Python 3.7+."""
    return mock.call_args[1]
