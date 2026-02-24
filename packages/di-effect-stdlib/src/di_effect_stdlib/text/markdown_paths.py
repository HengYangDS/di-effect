"""Removed Markdown-only path helper.

Responsibility: Fail fast for legacy imports of the Markdown-only helper.
Usage: Import iter_text_paths from di_effect_stdlib.text.paths instead.
Boundary: Raises ImportError to prevent compatibility shims.
"""

raise ImportError(
    'di_effect_stdlib.text.markdown_paths was removed; use '
    'di_effect_stdlib.text.paths.iter_text_paths instead.'
)
