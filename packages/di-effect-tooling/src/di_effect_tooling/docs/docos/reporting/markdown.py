"""DocOS Markdown report helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence

# ============================================================================
# Public API
# ============================================================================


def render_markdown_table(headers: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    """Render a compact GitHub-flavored Markdown table."""
    lines = [
        '| {} |'.format(' | '.join(headers)),
        '| {} |'.format(' | '.join('---' for _ in headers)),
    ]
    for row in rows:
        lines.append('| {} |'.format(' | '.join(str(item) for item in row)))
    return '\n'.join(lines) + '\n'
