"""Quality inventory common helpers.

Responsibility: Normalize shared tokens and table cells for inventory modules.
Usage: Import safe_string/string_list/script-token helpers from repo inventory code.
Boundary: Pure normalization helpers only; no filesystem or process mutation.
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
    """Return normalized string representation.

    Args:
        value (object): Raw candidate value.

    Returns:
        str: Trimmed string when value is a string; otherwise empty.
    """
    if not isinstance(value, str):
        return ''
    return value.strip()


def string_list(value: object) -> List[str]:
    """Return list of non-empty strings.

    Args:
        value (object): Raw candidate list.

    Returns:
        List[str]: Ordered non-empty string items.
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
    """Normalize a script/module token into a repo-relative script path.

    Args:
        token (str): Script path or module token.

    Returns:
        str: Normalized repo-relative script token.
    """
    cleaned = token.strip().replace('\\', '/')
    if cleaned.endswith('.py'):
        return cleaned
    if cleaned.startswith('scripts.'):
        return cleaned.replace('.', '/') + '.py'
    return cleaned


def module_token_to_script_path(token: str) -> str:
    """Convert a scripts.* module token into a repo-relative script path.

    Args:
        token (str): Candidate scripts.* module token.

    Returns:
        str: Repo-relative script path when token matches one script module.
    """
    normalized = normalize_script_token(token)
    if normalized.startswith('scripts/') and normalized.endswith('.py'):
        return normalized
    return ''


def looks_like_python_executable(token: str) -> bool:
    """Return whether one token points to a Python executable.

    Args:
        token (str): Candidate executable token.

    Returns:
        bool: True when the basename starts with ``python``.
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
        command (Sequence[str]): Raw command tokens.
        root (Optional[Path]): Optional repo root used to relativize absolute paths.

    Returns:
        List[str]: Normalized token sequence.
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
    """Escape one Markdown table cell.

    Args:
        value (str): Raw cell text.

    Returns:
        str: Escaped Markdown-safe cell text.
    """
    return value.replace('|', '\\|')
