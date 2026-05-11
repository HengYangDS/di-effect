"""Mermaid label text helpers."""

# ============================================================================
# Imports
# ============================================================================

import re

# ============================================================================
# Types and Constants
# ============================================================================

_BR_TAG_RE = re.compile(r'<br\s*/?>', re.IGNORECASE)

# ============================================================================
# Public API
# ============================================================================


def max_visible_segment_len(label: str) -> int:
    """Return the longest visible Mermaid label segment length."""
    segments = [segment.strip() for segment in _BR_TAG_RE.split(str(label))]
    return max((len(segment) for segment in segments if segment), default=0)
