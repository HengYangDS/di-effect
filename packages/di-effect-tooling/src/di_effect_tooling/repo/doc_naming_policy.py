"""Doc naming policy helpers.

Responsibility: Load naming patterns and structured exception registries from policy TOML.
Usage: Import constants in doc naming checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import date
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Mapping
from typing import NamedTuple
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_NAMING_POLICY_DEFAULT_PATH',
    'DOC_NAMING_POLICY_ENV',
    'DOC_NAMING_POLICY_PATH',
    'DOC_NAMING_GOVERNED_ROOT',
    'DOC_NAMING_GENERAL_PATTERN',
    'DOC_NAMING_ORDERED_PATTERN',
    'DOC_NAMING_ADR_PATTERN',
    'DOC_NAMING_FORBIDDEN_PATTERN',
    'DOC_NAMING_DOCS_CONVENTION_FILE_EXCEPTIONS',
    'DOC_NAMING_REPO_CONVENTION_FILE_EXCEPTIONS',
    'DOC_NAMING_ROOT_ALLOW_FILE_EXCEPTIONS',
    'DOC_NAMING_ORDERED_DIR_EXCEPTIONS',
    'DOC_NAMING_EXEMPT_DIR_EXCEPTIONS',
    'DOC_NAMING_DOCS_CONVENTION_FILES',
    'DOC_NAMING_REPO_CONVENTION_FILES',
    'DOC_NAMING_EXEMPT_FILES',
    'DOC_NAMING_ORDERED_DIRS',
    'DOC_NAMING_EXEMPT_DIRS',
    'DOC_NAMING_ROOT_ALLOW_FILES',
    'DocNamingExceptionEntry',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_NAMING_POLICY_ENV = 'DI_EFFECT_DOC_NAMING_POLICY_PATH'
DOC_NAMING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_naming.toml')
DOC_NAMING_POLICY_PATH = DOC_NAMING_POLICY_DEFAULT_PATH.as_posix()
_DIR_SEGMENT_RE = re.compile(r'[a-z0-9_][a-z0-9_-]*$')
DOC_NAMING_GOVERNED_ROOT: str
DOC_NAMING_GENERAL_PATTERN: str
DOC_NAMING_ORDERED_PATTERN: str
DOC_NAMING_ADR_PATTERN: str
DOC_NAMING_FORBIDDEN_PATTERN: str
DOC_NAMING_DOCS_CONVENTION_FILE_EXCEPTIONS: Tuple['DocNamingExceptionEntry', ...]
DOC_NAMING_REPO_CONVENTION_FILE_EXCEPTIONS: Tuple['DocNamingExceptionEntry', ...]
DOC_NAMING_ROOT_ALLOW_FILE_EXCEPTIONS: Tuple['DocNamingExceptionEntry', ...]
DOC_NAMING_ORDERED_DIR_EXCEPTIONS: Tuple['DocNamingExceptionEntry', ...]
DOC_NAMING_EXEMPT_DIR_EXCEPTIONS: Tuple['DocNamingExceptionEntry', ...]
DOC_NAMING_DOCS_CONVENTION_FILES: Tuple[str, ...]
DOC_NAMING_REPO_CONVENTION_FILES: Tuple[str, ...]
DOC_NAMING_EXEMPT_FILES: Tuple[str, ...]
DOC_NAMING_ORDERED_DIRS: Tuple[str, ...]
DOC_NAMING_EXEMPT_DIRS: Tuple[str, ...]
DOC_NAMING_ROOT_ALLOW_FILES: Tuple[str, ...]
DOC_NAMING_NAME_PATTERN: str
DOC_NAMING_DOUBLE_PREFIX_PATTERN: str
DOC_NAMING_ADR_ALLOW_FILES: Tuple[str, ...]


class DocNamingExceptionEntry(NamedTuple):
    """One structured doc naming exception entry.

    Attributes:
        value (str): Exception value for the target category.
        owner (str): Owner accountable for the exception.
        reason (str): Human-readable reason for the exception.
        expires_on (date): Review expiry date for the exception.
    """

    value: str
    owner: str
    reason: str
    expires_on: date


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(raw: object, *, label: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _as_pattern(raw: object, *, label: str) -> str:
    token = _as_string(raw, label=label)
    re.compile(token)
    return token


def _as_iso_date(raw: object, *, label: str) -> date:
    token = _as_string(raw, label=label)
    try:
        return date.fromisoformat(token)
    except ValueError as exc:
        raise ValueError(f'{label} must use YYYY-MM-DD: {token!r}') from exc


def _normalize_filename(raw: object, *, label: str) -> str:
    token = _as_string(raw, label=label)
    if '/' in token or '\\' in token:
        raise ValueError(f'{label} must be a single filename, not a path: {token!r}')
    if not token.endswith('.md'):
        raise ValueError(f'{label} must name a Markdown file: {token!r}')
    return token


def _normalize_root_markdown_path(raw: object, *, label: str) -> str:
    token = _as_string(raw, label=label).replace('\\', '/').strip('/')
    if '/' in token:
        raise ValueError(f'{label} must be repo-root relative without subdirectories: {token!r}')
    if not token.endswith('.md'):
        raise ValueError(f'{label} must name a Markdown file: {token!r}')
    return token


def _normalize_rel_dir_path(raw: object, *, label: str) -> str:
    token = _as_string(raw, label=label).replace('\\', '/').strip('/')
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _normalize_dir_segment(raw: object, *, label: str) -> str:
    token = _as_string(raw, label=label).replace('\\', '/').strip('/')
    if '/' in token:
        raise ValueError(f'{label} must be a single directory segment: {token!r}')
    if not _DIR_SEGMENT_RE.fullmatch(token):
        raise ValueError(f'{label} must be a lowercase directory segment: {token!r}')
    return token


def _as_exception_tuple(
    raw: object,
    *,
    label: str,
    value_field: str,
    value_kind: str,
) -> Tuple[DocNamingExceptionEntry, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    entries = []
    seen = set()
    today = datetime.now(timezone.utc).date()
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError(f'Expected {label} list[table]')
        item = cast(Mapping[str, object], raw_item)
        entry_label = f'{label}.{value_field}'
        raw_value = item.get(value_field)
        if value_kind == 'filename':
            value = _normalize_filename(raw_value, label=entry_label)
        elif value_kind == 'root_markdown_path':
            value = _normalize_root_markdown_path(raw_value, label=entry_label)
        elif value_kind == 'dir_segment':
            value = _normalize_dir_segment(raw_value, label=entry_label)
        else:
            raise ValueError(f'Unsupported doc naming exception kind: {value_kind}')
        if value in seen:
            raise ValueError(f'Duplicate {label} entry: {value}')
        seen.add(value)
        owner = _as_string(item.get('owner'), label=f'{label}.{value}.owner')
        reason = _as_string(item.get('reason'), label=f'{label}.{value}.reason')
        expires_on = _as_iso_date(item.get('expires_on'), label=f'{label}.{value}.expires_on')
        if expires_on < today:
            raise ValueError(f'{label}.{value}.expires_on expired on {expires_on.isoformat()}')
        entries.append(
            DocNamingExceptionEntry(
                value=value,
                owner=owner,
                reason=reason,
                expires_on=expires_on,
            )
        )
    return tuple(entries)


def _entry_values(entries: Tuple[DocNamingExceptionEntry, ...]) -> Tuple[str, ...]:
    return tuple(entry.value for entry in entries)


def _apply_payload(payload: dict) -> None:
    global DOC_NAMING_GOVERNED_ROOT  # noqa: PLW0603
    global DOC_NAMING_GENERAL_PATTERN  # noqa: PLW0603
    global DOC_NAMING_ORDERED_PATTERN  # noqa: PLW0603
    global DOC_NAMING_ADR_PATTERN  # noqa: PLW0603
    global DOC_NAMING_FORBIDDEN_PATTERN  # noqa: PLW0603
    global DOC_NAMING_DOCS_CONVENTION_FILE_EXCEPTIONS  # noqa: PLW0603
    global DOC_NAMING_REPO_CONVENTION_FILE_EXCEPTIONS  # noqa: PLW0603
    global DOC_NAMING_ROOT_ALLOW_FILE_EXCEPTIONS  # noqa: PLW0603
    global DOC_NAMING_ORDERED_DIR_EXCEPTIONS  # noqa: PLW0603
    global DOC_NAMING_EXEMPT_DIR_EXCEPTIONS  # noqa: PLW0603
    global DOC_NAMING_DOCS_CONVENTION_FILES  # noqa: PLW0603
    global DOC_NAMING_REPO_CONVENTION_FILES  # noqa: PLW0603
    global DOC_NAMING_EXEMPT_FILES  # noqa: PLW0603
    global DOC_NAMING_ORDERED_DIRS  # noqa: PLW0603
    global DOC_NAMING_EXEMPT_DIRS  # noqa: PLW0603
    global DOC_NAMING_ROOT_ALLOW_FILES  # noqa: PLW0603
    global DOC_NAMING_NAME_PATTERN  # noqa: PLW0603
    global DOC_NAMING_DOUBLE_PREFIX_PATTERN  # noqa: PLW0603
    global DOC_NAMING_ADR_ALLOW_FILES  # noqa: PLW0603

    scope = payload.get('scope', {})
    if not isinstance(scope, dict):
        raise TypeError(f'Expected scope table, got {type(scope).__name__}')
    DOC_NAMING_GOVERNED_ROOT = _normalize_rel_dir_path(
        scope.get('governed_root', 'docs'),
        label='scope.governed_root',
    )

    patterns = payload['patterns']
    DOC_NAMING_GENERAL_PATTERN = _as_pattern(patterns['general'], label='patterns.general')
    DOC_NAMING_ORDERED_PATTERN = _as_pattern(patterns['ordered'], label='patterns.ordered')
    DOC_NAMING_ADR_PATTERN = _as_pattern(patterns['adr'], label='patterns.adr')
    DOC_NAMING_FORBIDDEN_PATTERN = _as_pattern(patterns['forbidden'], label='patterns.forbidden')

    allow = payload.get('allow', {})
    if not isinstance(allow, dict):
        raise TypeError(f'Expected allow table, got {type(allow).__name__}')
    DOC_NAMING_DOCS_CONVENTION_FILE_EXCEPTIONS = _as_exception_tuple(
        allow.get('docs_convention_files', []),
        label='allow.docs_convention_files',
        value_field='name',
        value_kind='filename',
    )
    DOC_NAMING_REPO_CONVENTION_FILE_EXCEPTIONS = _as_exception_tuple(
        allow.get('repo_convention_files', []),
        label='allow.repo_convention_files',
        value_field='name',
        value_kind='filename',
    )
    DOC_NAMING_ROOT_ALLOW_FILE_EXCEPTIONS = _as_exception_tuple(
        allow.get('root_allow_files', []),
        label='allow.root_allow_files',
        value_field='path',
        value_kind='root_markdown_path',
    )
    DOC_NAMING_ORDERED_DIR_EXCEPTIONS = _as_exception_tuple(
        allow.get('ordered_dirs', []),
        label='allow.ordered_dirs',
        value_field='name',
        value_kind='dir_segment',
    )
    DOC_NAMING_EXEMPT_DIR_EXCEPTIONS = _as_exception_tuple(
        allow.get('exempt_dirs', []),
        label='allow.exempt_dirs',
        value_field='name',
        value_kind='dir_segment',
    )

    DOC_NAMING_DOCS_CONVENTION_FILES = _entry_values(DOC_NAMING_DOCS_CONVENTION_FILE_EXCEPTIONS)
    DOC_NAMING_REPO_CONVENTION_FILES = _entry_values(DOC_NAMING_REPO_CONVENTION_FILE_EXCEPTIONS)
    DOC_NAMING_ROOT_ALLOW_FILES = _entry_values(DOC_NAMING_ROOT_ALLOW_FILE_EXCEPTIONS)
    DOC_NAMING_ORDERED_DIRS = _entry_values(DOC_NAMING_ORDERED_DIR_EXCEPTIONS)
    DOC_NAMING_EXEMPT_DIRS = _entry_values(DOC_NAMING_EXEMPT_DIR_EXCEPTIONS)
    DOC_NAMING_EXEMPT_FILES = DOC_NAMING_DOCS_CONVENTION_FILES

    # Legacy aliases
    DOC_NAMING_NAME_PATTERN = DOC_NAMING_GENERAL_PATTERN
    DOC_NAMING_DOUBLE_PREFIX_PATTERN = DOC_NAMING_FORBIDDEN_PATTERN
    DOC_NAMING_ADR_ALLOW_FILES = DOC_NAMING_EXEMPT_FILES


# ============================================================================
# Module State
# ============================================================================

DOC_NAMING_GOVERNED_ROOT = ''
DOC_NAMING_GENERAL_PATTERN = ''
DOC_NAMING_ORDERED_PATTERN = ''
DOC_NAMING_ADR_PATTERN = ''
DOC_NAMING_FORBIDDEN_PATTERN = ''
DOC_NAMING_DOCS_CONVENTION_FILE_EXCEPTIONS = ()
DOC_NAMING_REPO_CONVENTION_FILE_EXCEPTIONS = ()
DOC_NAMING_ROOT_ALLOW_FILE_EXCEPTIONS = ()
DOC_NAMING_ORDERED_DIR_EXCEPTIONS = ()
DOC_NAMING_EXEMPT_DIR_EXCEPTIONS = ()
DOC_NAMING_DOCS_CONVENTION_FILES = ()
DOC_NAMING_REPO_CONVENTION_FILES = ()
DOC_NAMING_EXEMPT_FILES = ()
DOC_NAMING_ORDERED_DIRS = ()
DOC_NAMING_EXEMPT_DIRS = ()
DOC_NAMING_ROOT_ALLOW_FILES = ()
DOC_NAMING_NAME_PATTERN = ''
DOC_NAMING_DOUBLE_PREFIX_PATTERN = ''
DOC_NAMING_ADR_ALLOW_FILES = ()
_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_NAMING_POLICY_ENV,
    default_rel=DOC_NAMING_POLICY_DEFAULT_PATH,
)
if True:
    if not isinstance(_POLICY_PAYLOAD, dict):
        raise TypeError(
            f'Doc naming policy must load as a dict payload, got {type(_POLICY_PAYLOAD).__name__}'
        )
    _apply_payload(_POLICY_PAYLOAD)
