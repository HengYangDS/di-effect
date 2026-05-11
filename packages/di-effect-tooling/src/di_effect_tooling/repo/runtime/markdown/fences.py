"""Markdown fence-state helpers.

Responsibility: Track fenced-code boundaries for markdown normalization passes.
Usage: Call update_fence_state while scanning markdown lines.
Boundary: Fence detection only; no document rewriting.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Optional
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')

# ============================================================================
# Public API
# ============================================================================


def update_fence_state(
    line: str,
    fence: Optional[str],
    fence_len: int,
) -> Tuple[Optional[str], int, bool]:
    """Return the next fenced-code state for one markdown line."""
    match = FENCE_RE.match(line)
    if not match:
        return fence, fence_len, False
    fence_chars = match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True
