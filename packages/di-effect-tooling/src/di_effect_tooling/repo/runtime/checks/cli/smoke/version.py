"""CLI smoke version-probe detection helpers.

Responsibility: Decide whether help output exposes a standalone ``--version`` probe.
Usage: Imported by CLI smoke execution paths before running optional version checks.
Boundary: Help-output parsing only; command execution stays in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import re

# ============================================================================
# Types and Constants
# ============================================================================

_VERSION_FLAG_RE = re.compile(r'(?<![\w-])--version(?![\w-])')
_NO_VERSION_FLAG_RE = re.compile(r'(?<![\w-])--no-version(?![\w-])')
_VERSION_VALUE_OPTION_RE = re.compile(
    r'(?<![\w-])--version(?![\w-])\s+'
    r'(?:TEXT|INTEGER|FLOAT|PATH|FILE|DIRECTORY|UUID|DATE|DATETIME|CHOICE)\b'
)

# ============================================================================
# Public API
# ============================================================================


def should_check_version(output: str) -> bool:
    """Return whether help output advertises a standalone ``--version`` flag."""
    if _VERSION_FLAG_RE.search(output) is None:
        return False
    if _NO_VERSION_FLAG_RE.search(output) is not None:
        return False
    return _VERSION_VALUE_OPTION_RE.search(output) is None
