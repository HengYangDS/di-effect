"""Doc format policy helpers.

Responsibility: Load documentation format thresholds and allowlists from TOML.
Usage: Import constants in doc format checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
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

DOC_FORMAT_MAX_ISSUES_PER_FILE = None  # type: object
DOC_FORMAT_MAX_FILES = None  # type: object
DOC_FORMAT_DEFAULT_MAX_JOBS = None  # type: object
DOC_FORMAT_BASELINE_PATH = None  # type: object
DOC_FORMAT_MIN_TABLE_COLS = None  # type: object
DOC_FORMAT_MAX_TABLE_COLS = None  # type: object
DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT = None  # type: object
DOC_FORMAT_ALLOWED_FENCE_LANGS = None  # type: object
DOC_FORMAT_COMMAND_FENCE_LANGS = None  # type: object
DOC_FORMAT_BASH_PROMPT_PREFIXES = None  # type: object
DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_int(raw: object, *, minimum: int = 1) -> int:
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str):
        value = int(raw.strip())
    else:
        raise TypeError(f'Expected int-like value, got {type(raw).__name__}')
    if value < minimum:
        raise ValueError(f'Expected int >= {minimum}, got {value}')
    return value


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip().lower()
        if token:
            values.append(token)
    return tuple(values)


def _as_prompt_tuple(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        if item:
            values.append(item)
    return tuple(values)


def _as_optional_rel_path(raw: object) -> Optional[Path]:
    if not isinstance(raw, str):
        raise TypeError(f'Expected str path, got {type(raw).__name__}')
    token = normalize_rel_path(raw)
    if not token:
        return None
    return Path(token)


def _apply_payload(payload: dict) -> None:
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

    limits = payload['limits']
    DOC_FORMAT_MAX_ISSUES_PER_FILE = _as_int(limits['max_issues_per_file'])
    DOC_FORMAT_MAX_FILES = _as_int(limits['max_files'])
    DOC_FORMAT_DEFAULT_MAX_JOBS = _as_int(limits['default_max_jobs'])
    DOC_FORMAT_BASELINE_PATH = _as_optional_rel_path(limits['baseline_path'])

    tables = payload['tables']
    DOC_FORMAT_MIN_TABLE_COLS = _as_int(tables['min_cols'])
    DOC_FORMAT_MAX_TABLE_COLS = _as_int(tables['max_cols'])
    DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT = _as_int(tables['ordered_list_subitem_indent'])

    code_fences = payload['code_fences']
    DOC_FORMAT_ALLOWED_FENCE_LANGS = _as_string_tuple(code_fences['allowed_languages'])
    DOC_FORMAT_COMMAND_FENCE_LANGS = _as_string_tuple(code_fences['command_languages'])
    DOC_FORMAT_BASH_PROMPT_PREFIXES = _as_prompt_tuple(code_fences['bash_prompt_prefixes'])
    DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES = _as_prompt_tuple(
        code_fences['powershell_prompt_prefixes']
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_FORMAT_POLICY_ENV,
    default_rel=DOC_FORMAT_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
