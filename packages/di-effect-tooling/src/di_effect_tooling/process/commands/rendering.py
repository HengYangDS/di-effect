"""Process command rendering helpers.

Responsibility: render command argv payloads into display-only command text.
Usage: import where human-readable command text is needed for reports, hints, or logs.
Boundary: presentation only; command construction and execution stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

# ============================================================================
# Public API
# ============================================================================


def format_command(argv: Sequence[str]) -> str:
    """Render command argv into shell-friendly display text."""
    parts = []
    for token in argv:
        text = str(token or '').strip()
        if not text:
            continue
        parts.append(
            '"{}"'.format(text.replace('"', '\\"')) if ' ' in text or '\t' in text else text
        )
    return ' '.join(parts)
