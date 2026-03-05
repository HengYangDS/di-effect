"""Shared lint/doc gate policy loaded from repository config.

Responsibility: Centralize scope and strictness defaults for lint/doc scripts.
Usage: Import constants in scripts to avoid duplicated hardcoded defaults.
Boundary: Parse policy file with safe fallback to built-in defaults.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_CHECKS_CODESPELL_SCOPE',
    'DOC_CHECKS_LOCAL_ANCHORS_ENABLED',
    'DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY',
    'DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS',
    'DOC_CHECKS_LYCHEE_SCOPE',
    'DOC_LINKS_DEFAULT_ROOT',
    'DOC_MODULES_DEFAULT_PATHS',
    'DOC_MODULES_LOCAL_PREFIXES',
    'DOC_MODULES_PLACEHOLDER_MARKERS',
    'DOC_MODULES_PLACEHOLDER_TOKENS',
    'DOC_MODULES_TOKEN_WRAPPERS',
    'LINT_GATES_POLICY_DEFAULT_PATH',
    'LINT_GATES_POLICY_ENV',
    'LINT_GATES_POLICY_PATH',
    'VALE_BATCH_SIZE',
    'VALE_DEFAULT_PATHS',
    'VALE_DOC_EXTENSIONS',
    'VALE_EXCLUDE_PREFIXES',
    'VALE_INCLUDE_SSOT_DEFAULT',
]

# ============================================================================
# Types and Constants
# ============================================================================

LINT_GATES_POLICY_ENV = 'DI_EFFECT_LINT_GATES_POLICY_PATH'
LINT_GATES_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/lint_gates.toml')
LINT_GATES_POLICY_PATH = LINT_GATES_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_DOC_CHECKS_CODESPELL_SCOPE = (
    'docs',
    'rules',
    'examples',
    'changes',
    'README.md',
)
_DEFAULT_DOC_CHECKS_LYCHEE_SCOPE = ('.',)
_DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_ENABLED = True
_DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY = True
_DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS = True

_DEFAULT_DOC_MODULES_DEFAULT_PATHS = (
    'docs',
    'rules',
    'examples',
    'changes',
    'README.md',
)
_DEFAULT_DOC_MODULES_LOCAL_PREFIXES = ('examples.', 'scripts.')
_DEFAULT_DOC_MODULES_PLACEHOLDER_MARKERS = ('$', '{', '}', '<', '>', '[', ']')
_DEFAULT_DOC_MODULES_PLACEHOLDER_TOKENS = ('path.to', 'your_example', 'your.example')
_DEFAULT_DOC_MODULES_TOKEN_WRAPPERS = '`|'  # noqa: S105

_DEFAULT_VALE_DEFAULT_PATHS = (
    'docs',
    'rules',
    'examples',
    'changes',
    'README.md',
)
_DEFAULT_VALE_DOC_EXTENSIONS = ('.md',)
_DEFAULT_VALE_EXCLUDE_PREFIXES = (
    '.git/',
    '.venv/',
    'venv/',
    'var/',
    'node_modules/',
    'dist/',
    'build/',
    '.tox/',
)
_DEFAULT_VALE_INCLUDE_SSOT_DEFAULT = True
_DEFAULT_VALE_BATCH_SIZE = 200

_DEFAULT_DOC_LINKS_DEFAULT_ROOT = '.'

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_rel_path(value: str) -> str:
    token = value.replace('\\', '/').strip()
    if token.startswith('./'):
        token = token[2:]
    return token


def _normalize_prefix(value: str) -> str:
    return value.replace('\\', '/').strip()


def _as_string_tuple(
    raw: object,
    *,
    fallback: Sequence[str],
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = _normalize_rel_path(item) if normalize_paths else _normalize_prefix(item)
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _as_bool(raw: object, default: bool) -> bool:
    if isinstance(raw, bool):
        return raw
    return default


def _as_int(raw: object, default: int, *, minimum: int = 1) -> int:
    if not isinstance(raw, int):
        return default
    return raw if raw >= minimum else default


def _as_extensions(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        return tuple(fallback)
    items = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip().lower()
        if not token:
            continue
        if not token.startswith('.'):
            token = '.' + token
        items.append(token)
    return tuple(items) if items else tuple(fallback)


def _resolve_default_policy_path() -> Path:
    cwd = Path.cwd().resolve()
    for base in [cwd, *cwd.parents]:
        candidate = (base / LINT_GATES_POLICY_DEFAULT_PATH).resolve()
        if candidate.is_file():
            return candidate
    return (cwd / LINT_GATES_POLICY_DEFAULT_PATH).resolve()


def _resolve_policy_path() -> Path:
    raw = os.environ.get(LINT_GATES_POLICY_ENV, '').strip()
    if not raw:
        return _resolve_default_policy_path()
    configured = Path(raw).expanduser()
    if configured.is_absolute():
        return configured.resolve()
    return (Path.cwd().resolve() / configured).resolve()


def _load_payload(path: Path) -> Optional[dict]:
    if not path.is_file():
        return None
    try:
        text = read_text(path, encoding='utf-8-sig')
        payload = tomllib.loads(text)
    except Exception:  # noqa: BLE001 - keep defaults on invalid policy files
        return None
    return payload if isinstance(payload, dict) else None


def _apply_payload(payload: dict) -> None:
    global DOC_CHECKS_CODESPELL_SCOPE  # noqa: PLW0603
    global DOC_CHECKS_LYCHEE_SCOPE  # noqa: PLW0603
    global DOC_CHECKS_LOCAL_ANCHORS_ENABLED  # noqa: PLW0603
    global DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY  # noqa: PLW0603
    global DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS  # noqa: PLW0603
    global DOC_MODULES_DEFAULT_PATHS  # noqa: PLW0603
    global DOC_MODULES_LOCAL_PREFIXES  # noqa: PLW0603
    global DOC_MODULES_PLACEHOLDER_MARKERS  # noqa: PLW0603
    global DOC_MODULES_PLACEHOLDER_TOKENS  # noqa: PLW0603
    global DOC_MODULES_TOKEN_WRAPPERS  # noqa: PLW0603
    global VALE_DEFAULT_PATHS  # noqa: PLW0603
    global VALE_DOC_EXTENSIONS  # noqa: PLW0603
    global VALE_EXCLUDE_PREFIXES  # noqa: PLW0603
    global VALE_INCLUDE_SSOT_DEFAULT  # noqa: PLW0603
    global VALE_BATCH_SIZE  # noqa: PLW0603
    global DOC_LINKS_DEFAULT_ROOT  # noqa: PLW0603

    doc_checks = payload.get('doc_checks')
    if isinstance(doc_checks, dict):
        DOC_CHECKS_CODESPELL_SCOPE = _as_string_tuple(
            doc_checks.get('codespell_scope'),
            fallback=_DEFAULT_DOC_CHECKS_CODESPELL_SCOPE,
            normalize_paths=True,
        )
        DOC_CHECKS_LYCHEE_SCOPE = _as_string_tuple(
            doc_checks.get('lychee_scope'),
            fallback=_DEFAULT_DOC_CHECKS_LYCHEE_SCOPE,
            normalize_paths=True,
        )
        DOC_CHECKS_LOCAL_ANCHORS_ENABLED = _as_bool(
            doc_checks.get('local_anchors_enabled'),
            _DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_ENABLED,
        )
        DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY = _as_bool(
            doc_checks.get('local_anchors_file_only'),
            _DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY,
        )
        DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS = _as_bool(
            doc_checks.get('local_anchors_include_fragments'),
            _DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS,
        )

    doc_modules = payload.get('doc_modules')
    if isinstance(doc_modules, dict):
        DOC_MODULES_DEFAULT_PATHS = _as_string_tuple(
            doc_modules.get('default_paths'),
            fallback=_DEFAULT_DOC_MODULES_DEFAULT_PATHS,
            normalize_paths=True,
        )
        DOC_MODULES_LOCAL_PREFIXES = _as_string_tuple(
            doc_modules.get('local_prefixes'),
            fallback=_DEFAULT_DOC_MODULES_LOCAL_PREFIXES,
        )
        DOC_MODULES_PLACEHOLDER_MARKERS = _as_string_tuple(
            doc_modules.get('placeholder_markers'),
            fallback=_DEFAULT_DOC_MODULES_PLACEHOLDER_MARKERS,
        )
        DOC_MODULES_PLACEHOLDER_TOKENS = _as_string_tuple(
            doc_modules.get('placeholder_tokens'),
            fallback=_DEFAULT_DOC_MODULES_PLACEHOLDER_TOKENS,
        )
        raw_wrappers = doc_modules.get('token_wrappers')
        if isinstance(raw_wrappers, str) and raw_wrappers.strip():
            DOC_MODULES_TOKEN_WRAPPERS = raw_wrappers.strip()

    vale = payload.get('vale')
    if isinstance(vale, dict):
        VALE_DEFAULT_PATHS = _as_string_tuple(
            vale.get('default_paths'),
            fallback=_DEFAULT_VALE_DEFAULT_PATHS,
            normalize_paths=True,
        )
        VALE_DOC_EXTENSIONS = _as_extensions(
            vale.get('doc_extensions'),
            fallback=_DEFAULT_VALE_DOC_EXTENSIONS,
        )
        VALE_EXCLUDE_PREFIXES = _as_string_tuple(
            vale.get('exclude_prefixes'),
            fallback=_DEFAULT_VALE_EXCLUDE_PREFIXES,
        )
        VALE_INCLUDE_SSOT_DEFAULT = _as_bool(
            vale.get('include_ssot_default'),
            _DEFAULT_VALE_INCLUDE_SSOT_DEFAULT,
        )
        VALE_BATCH_SIZE = _as_int(
            vale.get('batch_size'),
            _DEFAULT_VALE_BATCH_SIZE,
        )

    doc_links = payload.get('doc_links')
    if isinstance(doc_links, dict):
        raw_root = doc_links.get('default_root')
        if isinstance(raw_root, str) and raw_root.strip():
            DOC_LINKS_DEFAULT_ROOT = _normalize_rel_path(raw_root)


def _load_policy() -> bool:
    path = _resolve_policy_path()
    payload = _load_payload(path)
    if payload is None:
        return False
    _apply_payload(payload)
    return True


# ============================================================================
# Module State
# ============================================================================

DOC_CHECKS_CODESPELL_SCOPE = tuple(_DEFAULT_DOC_CHECKS_CODESPELL_SCOPE)
DOC_CHECKS_LYCHEE_SCOPE = tuple(_DEFAULT_DOC_CHECKS_LYCHEE_SCOPE)
DOC_CHECKS_LOCAL_ANCHORS_ENABLED = _DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_ENABLED
DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY = _DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY
DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS = _DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS

DOC_MODULES_DEFAULT_PATHS = tuple(_DEFAULT_DOC_MODULES_DEFAULT_PATHS)
DOC_MODULES_LOCAL_PREFIXES = tuple(_DEFAULT_DOC_MODULES_LOCAL_PREFIXES)
DOC_MODULES_PLACEHOLDER_MARKERS = tuple(_DEFAULT_DOC_MODULES_PLACEHOLDER_MARKERS)
DOC_MODULES_PLACEHOLDER_TOKENS = tuple(_DEFAULT_DOC_MODULES_PLACEHOLDER_TOKENS)
DOC_MODULES_TOKEN_WRAPPERS = _DEFAULT_DOC_MODULES_TOKEN_WRAPPERS

VALE_DEFAULT_PATHS = tuple(_DEFAULT_VALE_DEFAULT_PATHS)
VALE_DOC_EXTENSIONS = tuple(_DEFAULT_VALE_DOC_EXTENSIONS)
VALE_EXCLUDE_PREFIXES = tuple(_DEFAULT_VALE_EXCLUDE_PREFIXES)
VALE_INCLUDE_SSOT_DEFAULT = _DEFAULT_VALE_INCLUDE_SSOT_DEFAULT
VALE_BATCH_SIZE = _DEFAULT_VALE_BATCH_SIZE

DOC_LINKS_DEFAULT_ROOT = _DEFAULT_DOC_LINKS_DEFAULT_ROOT

_LINT_POLICY_LOADED = _load_policy()
