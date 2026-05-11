"""Error message helpers for type guard casting surfaces.

Responsibility: Format consistent cast failure messages shared by type guard modules.
Usage: Import from casting error helpers that need stable message wording.
Boundary: No exception construction or runtime casting.
"""

# ============================================================================
# Public API
# ============================================================================


def format_cast_message(
    value: object,
    target_type: str,
    *,
    use_type_name: bool,
    reason: str = '',
) -> str:
    """Format a cast failure message."""
    if use_type_name:
        msg = f'Cannot cast {type(value).__name__} to {target_type}'
    else:
        msg = f'Cannot cast {value!r} to {target_type}'
    if reason:
        msg += f': {reason}'
    return msg
