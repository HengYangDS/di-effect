"""Module-layout rule constants.

Responsibility: centralize shared constants used by module-layout rule and normalization helpers.
Usage: import from rule or normalization helpers that need divider or docstring constants.
Boundary: constants only; no AST parsing, policy IO, or reporting behavior.
"""

# ============================================================================
# Types and Constants
# ============================================================================

DIVIDER_LINE = '# ============================================================================'
MIN_CONTENT_SECTIONS = 2
DIVIDER_BLANK_DEFAULT = 1
DIVIDER_BLANK_ADJACENT = 2
DOCSTRING_LABELS = ('Responsibility:', 'Usage:', 'Boundary:')
DOCSTRING_MIN_LINES = 4
DOCSTRING_MAX_LINES = 6
DOCSTRING_BLANK_INDEX = 1
DOCSTRING_CLOSING_QUOTES = ('"""', "'''")
TYPE_STUB_DECORATORS = {'overload'}
DOCSTRING_IGNORE_DECORATORS = TYPE_STUB_DECORATORS
DOCSTRING_PRIVATE_REASON_LABELS = ('Notes:', 'Raises:')
