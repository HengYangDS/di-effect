"""Repository-relative glob matching helpers.

Responsibility: provide canonical path-aware glob semantics for repo-relative selectors.
Usage: import from repo policy and runtime modules that classify repository-relative paths.
Boundary: pure string/regex matching only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from functools import lru_cache
from typing import Sequence
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=None)
def glob_pattern_to_regex(pattern: str) -> str:
    """Return one anchored regex for a repo-relative glob pattern.

    Supported semantics:
    - ``*`` matches within one path segment only.
    - ``?`` matches one non-separator character.
    - ``**`` matches across path separators.
    - ``**/`` matches zero or more path segments.
    """
    regex_parts = []
    index = 0
    length = len(pattern)
    while index < length:
        pattern_char = pattern[index]
        if pattern.startswith('**/', index):
            regex_parts.append(r'(?:[^/]+/)*')
            index += 3
            continue
        if pattern.startswith('**', index):
            regex_parts.append(r'.*')
            index += 2
            continue
        if pattern_char == '*':
            regex_parts.append(r'[^/]*')
            index += 1
            continue
        if pattern_char == '?':
            regex_parts.append(r'[^/]')
            index += 1
            continue
        if pattern_char == '[':
            character_class, consumed = _translate_character_class(pattern[index:])
            regex_parts.append(character_class)
            index += consumed
            continue
        regex_parts.append(re.escape(pattern_char))
        index += 1
    return r'^{}$'.format(''.join(regex_parts))


def matches_path_glob(rel_path: str, pattern: str) -> bool:
    """Return whether one repo-relative path matches one canonical glob pattern."""
    return re.match(glob_pattern_to_regex(pattern), rel_path) is not None


def matches_any_path_glob(rel_path: str, patterns: Sequence[str]) -> bool:
    """Return whether one repo-relative path matches any canonical glob pattern."""
    return any(matches_path_glob(rel_path, pattern) for pattern in patterns)


# ============================================================================
# Private Helpers
# ============================================================================


def _translate_character_class(pattern: str) -> Tuple[str, int]:
    closing = pattern.find(']', 1)
    if closing < 0:
        return r'\[', 1
    content = pattern[1:closing]
    if not content:
        return r'\[\]', 2
    if content[0] == '!':
        content = '^' + content[1:]
    elif content[0] == '^':
        content = r'\^' + content[1:]
    return '[{}]'.format(content.replace('\\', r'\\')), closing + 1
