"""Doc format policy helpers.

Responsibility: Load documentation format thresholds and allowlists from TOML.
Usage: Import constants in doc format checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_FORMAT_ALLOWED_FENCE_LANGS',
    'DOC_FORMAT_BASH_PROMPT_PREFIXES',
    'DOC_FORMAT_BASELINE_PATH',
    'DOC_FORMAT_COMMAND_FENCE_LANGS',
    'DOC_FORMAT_DEFAULT_MAX_JOBS',
    'DOC_FORMAT_MAX_FILES',
    'DOC_FORMAT_MAX_ISSUES_PER_FILE',
    'DOC_FORMAT_MAX_TABLE_COLS',
    'DOC_FORMAT_MIN_TABLE_COLS',
    'DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT',
    'DOC_FORMAT_POLICY_DEFAULT_PATH',
    'DOC_FORMAT_POLICY_ENV',
    'DOC_FORMAT_POLICY_PATH',
    'DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_FORMAT_POLICY_ENV = 'DI_EFFECT_DOC_FORMAT_POLICY_PATH'
DOC_FORMAT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_format.toml')
DOC_FORMAT_POLICY_PATH = DOC_FORMAT_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_MAX_ISSUES_PER_FILE = 1
_DEFAULT_MAX_FILES = 1
_DEFAULT_DEFAULT_MAX_JOBS = 1
_DEFAULT_BASELINE_PATH = Path('.')
_DEFAULT_MIN_TABLE_COLS = 1
_DEFAULT_MAX_TABLE_COLS = 1
_DEFAULT_ORDERED_LIST_SUBITEM_INDENT = 1
_DEFAULT_ALLOWED_FENCE_LANGS = ()
_DEFAULT_COMMAND_FENCE_LANGS = ()
_DEFAULT_BASH_PROMPT_PREFIXES = ()
_DEFAULT_POWERSHELL_PROMPT_PREFIXES = ()

# ============================================================================
# Private Helpers
# ============================================================================


def _as_int(raw: object, *, fallback: int, minimum: int = 1) -> int:
    """Convert integer-like value to bounded int.

    Args:
        raw (object): Raw numeric payload.
        fallback (int): Default value when parsing fails.
        minimum (int): Inclusive minimum allowed value.

    Returns:
        int: Parsed bounded integer or fallback.
    """
    if isinstance(raw, int):
        return raw if raw >= minimum else fallback
    if isinstance(raw, str):
        try:
            parsed = int(raw.strip())
        except ValueError:
            return fallback
        return parsed if parsed >= minimum else fallback
    return fallback


def _as_string_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert raw list into normalized tuple of strings.

    Args:
        raw (object): Raw list-like payload.
        fallback (Sequence[str]): Default tuple when parsing fails.

    Returns:
        Tuple[str, ...]: Normalized lowercase string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip().lower()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _as_prompt_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert prompt prefix list into tuple preserving case.

    Args:
        raw (object): Raw list-like payload.
        fallback (Sequence[str]): Default tuple when parsing fails.

    Returns:
        Tuple[str, ...]: Prompt-prefix tuple preserving case.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _as_rel_path(raw: object, *, fallback: Path) -> Path:
    """Convert path-like string to normalized relative path.

    Args:
        raw (object): Raw path-like payload.
        fallback (Path): Default path when parsing fails.

    Returns:
        Path: Normalized relative path.
    """
    if not isinstance(raw, str):
        return Path(fallback)
    token = normalize_rel_path(raw)
    if not token:
        return Path(fallback)
    return Path(token)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global DOC_FORMAT_MAX_ISSUES_PER_FILE  # noqa: PLW0603
    global DOC_FORMAT_MAX_FILES  # noqa: PLW0603
    global DOC_FORMAT_DEFAULT_MAX_JOBS  # noqa: PLW0603
    global DOC_FORMAT_BASELINE_PATH  # noqa: PLW0603
    global DOC_FORMAT_MIN_TABLE_COLS  # noqa: PLW0603
    global DOC_FORMAT_MAX_TABLE_COLS  # noqa: PLW0603
    global DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT  # noqa: PLW0603
    global DOC_FORMAT_ALLOWED_FENCE_LANGS  # noqa: PLW0603
    global DOC_FORMAT_COMMAND_FENCE_LANGS  # noqa: PLW0603
    global DOC_FORMAT_BASH_PROMPT_PREFIXES  # noqa: PLW0603
    global DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES  # noqa: PLW0603

    limits = payload.get('limits')
    if isinstance(limits, dict):
        DOC_FORMAT_MAX_ISSUES_PER_FILE = _as_int(
            limits.get('max_issues_per_file'),
            fallback=_DEFAULT_MAX_ISSUES_PER_FILE,
        )
        DOC_FORMAT_MAX_FILES = _as_int(
            limits.get('max_files'),
            fallback=_DEFAULT_MAX_FILES,
        )
        DOC_FORMAT_DEFAULT_MAX_JOBS = _as_int(
            limits.get('default_max_jobs'),
            fallback=_DEFAULT_DEFAULT_MAX_JOBS,
        )
        DOC_FORMAT_BASELINE_PATH = _as_rel_path(
            limits.get('baseline_path'),
            fallback=_DEFAULT_BASELINE_PATH,
        )

    tables = payload.get('tables')
    if isinstance(tables, dict):
        DOC_FORMAT_MIN_TABLE_COLS = _as_int(
            tables.get('min_cols'),
            fallback=_DEFAULT_MIN_TABLE_COLS,
        )
        DOC_FORMAT_MAX_TABLE_COLS = _as_int(
            tables.get('max_cols'),
            fallback=_DEFAULT_MAX_TABLE_COLS,
        )
        DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT = _as_int(
            tables.get('ordered_list_subitem_indent'),
            fallback=_DEFAULT_ORDERED_LIST_SUBITEM_INDENT,
        )

    code_fences = payload.get('code_fences')
    if isinstance(code_fences, dict):
        DOC_FORMAT_ALLOWED_FENCE_LANGS = _as_string_tuple(
            code_fences.get('allowed_languages'),
            fallback=_DEFAULT_ALLOWED_FENCE_LANGS,
        )
        DOC_FORMAT_COMMAND_FENCE_LANGS = _as_string_tuple(
            code_fences.get('command_languages'),
            fallback=_DEFAULT_COMMAND_FENCE_LANGS,
        )
        DOC_FORMAT_BASH_PROMPT_PREFIXES = _as_prompt_tuple(
            code_fences.get('bash_prompt_prefixes'),
            fallback=_DEFAULT_BASH_PROMPT_PREFIXES,
        )
        DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES = _as_prompt_tuple(
            code_fences.get('powershell_prompt_prefixes'),
            fallback=_DEFAULT_POWERSHELL_PROMPT_PREFIXES,
        )


# ============================================================================
# Module State
# ============================================================================

DOC_FORMAT_MAX_ISSUES_PER_FILE = _DEFAULT_MAX_ISSUES_PER_FILE
DOC_FORMAT_MAX_FILES = _DEFAULT_MAX_FILES
DOC_FORMAT_DEFAULT_MAX_JOBS = _DEFAULT_DEFAULT_MAX_JOBS
DOC_FORMAT_BASELINE_PATH = Path(_DEFAULT_BASELINE_PATH)
DOC_FORMAT_MIN_TABLE_COLS = _DEFAULT_MIN_TABLE_COLS
DOC_FORMAT_MAX_TABLE_COLS = _DEFAULT_MAX_TABLE_COLS
DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT = _DEFAULT_ORDERED_LIST_SUBITEM_INDENT
DOC_FORMAT_ALLOWED_FENCE_LANGS = tuple(_DEFAULT_ALLOWED_FENCE_LANGS)
DOC_FORMAT_COMMAND_FENCE_LANGS = tuple(_DEFAULT_COMMAND_FENCE_LANGS)
DOC_FORMAT_BASH_PROMPT_PREFIXES = tuple(_DEFAULT_BASH_PROMPT_PREFIXES)
DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES = tuple(_DEFAULT_POWERSHELL_PROMPT_PREFIXES)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=DOC_FORMAT_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_MAX_ISSUES_PER_FILE = DOC_FORMAT_MAX_ISSUES_PER_FILE
_DEFAULT_MAX_FILES = DOC_FORMAT_MAX_FILES
_DEFAULT_DEFAULT_MAX_JOBS = DOC_FORMAT_DEFAULT_MAX_JOBS
_DEFAULT_BASELINE_PATH = DOC_FORMAT_BASELINE_PATH
_DEFAULT_MIN_TABLE_COLS = DOC_FORMAT_MIN_TABLE_COLS
_DEFAULT_MAX_TABLE_COLS = DOC_FORMAT_MAX_TABLE_COLS
_DEFAULT_ORDERED_LIST_SUBITEM_INDENT = DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT
_DEFAULT_ALLOWED_FENCE_LANGS = DOC_FORMAT_ALLOWED_FENCE_LANGS
_DEFAULT_COMMAND_FENCE_LANGS = DOC_FORMAT_COMMAND_FENCE_LANGS
_DEFAULT_BASH_PROMPT_PREFIXES = DOC_FORMAT_BASH_PROMPT_PREFIXES
_DEFAULT_POWERSHELL_PROMPT_PREFIXES = DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=DOC_FORMAT_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
