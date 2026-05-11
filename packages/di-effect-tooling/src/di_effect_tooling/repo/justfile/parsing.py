"""Justfile parsing primitives.

Responsibility: parse justfile recipe bodies into normalized command lines.
Usage: use from policy checks and inventory renderers that need justfile recipe semantics.
Boundary: text parsing only; no filesystem access, policy loading, or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Dict
from typing import List
from typing import Optional

# ============================================================================
# Types and Constants
# ============================================================================

_RECIPE_LINE_RE = re.compile(r'^([A-Za-z0-9][A-Za-z0-9_-]*)(?:\s+[^:]+)?:(?:\s+.*)?$')

# ============================================================================
# Public API
# ============================================================================


def parse_justfile_recipes(content: str) -> Dict[str, List[str]]:
    """Return justfile recipes keyed by recipe name with normalized command lines."""
    recipes: Dict[str, List[str]] = {}
    current: Optional[str] = None
    for raw in content.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if line.startswith((' ', '\t')):
            if current is None:
                continue
            command = _normalize_command_line(stripped)
            if command:
                recipes[current].append(command)
            continue
        if ':=' in line:
            current = None
            continue
        match = _RECIPE_LINE_RE.match(line)
        current = match.group(1) if match is not None else None
        if current is not None:
            recipes.setdefault(current, [])
    return recipes


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_command_line(stripped: str) -> str:
    command = stripped
    while command.startswith(('@', '-', '+')):
        command = command[1:].strip()
    return command
