"""Regression tests for the 2026-12-30 repository audit findings in di-effect-orchestration."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_orchestration.stream.core import StreamContext

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize("field", ["partition", "offset"])
def test_stream_context_refuses_booleans(field: str) -> None:
    with pytest.raises(ValueError, match="non-negative int"):
        StreamContext(**{field: True})
