"""Shared helpers for quality tooling inventory modules.

Responsibility: Normalize script, command, and Markdown-table tokens for inventory helpers.
Usage: Import from quality inventory analysis and rendering helpers.
Boundary: Pure string and path normalization only; no filesystem or process access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'looks_like_python_executable',
    'module_token_to_script_path',
    'normalize_command_tokens',
    'normalize_script_token',
    'safe_string',
    'string_list',
    'table_cell',
]

# ============================================================================
# Public API
# ============================================================================


def safe_string(value: object) -> str:
    """Normalize one optional string-like value.

    Args:
        value (object): Candidate value that may or may not be a string.

    Returns:
        str: Trimmed string value, or an empty string when the input is not a string.
    """
    if not isinstance(value, str):
        return ''
    return value.strip()


def string_list(value: object) -> List[str]:
    """Normalize one optional list of strings.

    Args:
        value (object): Candidate value that may or may not be a list of strings.

    Returns:
        List[str]: Non-empty trimmed string items from the input list.
    """
    if not isinstance(value, list):
        return []
    items: List[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            items.append(token)
    return items


def normalize_script_token(token: str) -> str:
    """Normalize one script or module token into a repo-relative script path.

    Args:
        token (str): Script path or `scripts.*` module token.

    Returns:
        str: Normalized repo-relative script path token.
    """
    cleaned = token.strip().replace('\\', '/')
    if cleaned.endswith('.py'):
        return cleaned
    if cleaned.startswith('scripts.'):
        return cleaned.replace('.', '/') + '.py'
    return cleaned


def module_token_to_script_path(token: str) -> str:
    """Convert one `scripts.*` module token into a repo-relative script path.

    Args:
        token (str): Script module token.

    Returns:
        str: Repo-relative script path when the token resolves to `scripts/...`, else an empty
            string.
    """
    normalized = normalize_script_token(token)
    if normalized.startswith('scripts/') and normalized.endswith('.py'):
        return normalized
    return ''


def looks_like_python_executable(token: str) -> bool:
    """Return whether one token looks like a Python executable path.

    Args:
        token (str): Command token to inspect.

    Returns:
        bool: True when the token points to a Python executable name or path.
    """
    cleaned = token.strip().replace('\\', '/')
    if not cleaned:
        return False
    name = Path(cleaned).name.lower()
    return name.startswith('python')


def normalize_command_tokens(
    command: Sequence[str],
    *,
    root: Optional[Path] = None,
) -> List[str]:
    """Normalize command tokens for cross-platform stability.

    Args:
        command (Sequence[str]): Command tokens to normalize.
        root (Optional[Path]): Repository root used to relativize absolute paths.

    Returns:
        List[str]: Normalized command tokens with stable Python executable and path handling.
    """
    root_prefix = ''
    if root is not None:
        root_prefix = root.resolve().as_posix().rstrip('/')
    normalized: List[str] = []
    for index, token in enumerate(command):
        cleaned = token.strip().replace('\\', '/')
        if not cleaned:
            continue
        if root_prefix:
            prefix = root_prefix + '/'
            if cleaned.lower().startswith(prefix.lower()):
                cleaned = cleaned[len(prefix) :]
        if index == 0 and looks_like_python_executable(cleaned):
            normalized.append('python')
            continue
        normalized.append(cleaned)
    return normalized


def table_cell(value: str) -> str:
    """Escape one Markdown table cell value.

    Args:
        value (str): Raw table cell text.

    Returns:
        str: Escaped cell text safe for pipe-delimited Markdown tables.
    """
    return value.replace('|', '\\|')
