"""Control-plane text presentation primitives.

Responsibility: Normalize compact text previews shared by analysis, views, and commands.
Usage: Import preview helpers when rendering bounded human-readable control-plane fragments.
Boundary: Pure token/text formatting only; no state projection or I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.text import collapsed_text_token
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Public API
# ============================================================================


def preview_text(value: object, *, limit: int = 64) -> str:
    """Return one single-line text preview."""
    token = collapsed_text_token(value)
    if not token:
        return ''
    if len(token) <= limit:
        return token
    return f'{token[: limit - 3].rstrip()}...'


def preview_tokens(values: object, *, limit: int = 3, overflow: str = 'count') -> str:
    """Return a comma-separated preview for normalized token values."""
    tokens = list_tokens(values)
    if not tokens:
        return ''
    preview = ', '.join(tokens[:limit])
    if len(tokens) > limit:
        preview = (
            f'{preview}, ...'
            if text_token(overflow) == 'ellipsis'
            else f'{preview}, +{len(tokens) - limit} more'
        )
    return preview
