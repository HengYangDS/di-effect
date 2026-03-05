"""Shared lint/doc gate policy loaded from repository config.

Responsibility: Centralize scope and strictness defaults for lint/doc scripts.
Usage: Import constants in scripts to avoid duplicated hardcoded defaults.
Boundary: Parse policy file with safe fallback to built-in defaults.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy
from di_effect_tooling.repo.policy_loader import normalize_rel_path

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
    'POLICY_GATE_BANDIT_MODES',
    'POLICY_GATE_IMPORT_LINTER_MODES',
    'POLICY_GATE_PIP_AUDIT_MODES',
    'QUALITY_INVENTORY_OUTPUT_JSON',
    'QUALITY_INVENTORY_OUTPUT_MD',
    'QUALITY_INVENTORY_POLICY_MODES',
    'PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS',
    'PYTHON_QUALITY_DOCSTRING_TARGET_DIRS',
    'PYTHON_QUALITY_PY36_EXTRA_ROOTS',
    'PYTHON_QUALITY_RUFF_SCOPE',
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

_DEFAULT_PYTHON_QUALITY_RUFF_SCOPE = (
    'packages',
    'scripts',
    'tests',
    'examples',
    'tools',
    'docs',
    'conftest.py',
    'sitecustomize.py',
)
_DEFAULT_PYTHON_QUALITY_DOCSTRING_TARGET_DIRS = (
    'packages',
    'scripts',
    'tools',
    'examples',
)
_DEFAULT_PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS = ('packages',)
_DEFAULT_PYTHON_QUALITY_PY36_EXTRA_ROOTS = ('examples', 'tests', 'scripts')

_DEFAULT_POLICY_GATE_IMPORT_LINTER_MODES = ('local', 'full', 'scheduled')
_DEFAULT_POLICY_GATE_BANDIT_MODES = ('scheduled',)
_DEFAULT_POLICY_GATE_PIP_AUDIT_MODES = ('scheduled',)

_DEFAULT_QUALITY_INVENTORY_OUTPUT_JSON = 'docs/_generated/quality_tooling_inventory.json'
_DEFAULT_QUALITY_INVENTORY_OUTPUT_MD = 'docs/_generated/quality_tooling_inventory.md'
_DEFAULT_QUALITY_INVENTORY_POLICY_MODES = ('full', 'scheduled')

# ============================================================================
# Private Helpers
# ============================================================================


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
        token = normalize_rel_path(item) if normalize_paths else _normalize_prefix(item)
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


def _as_modes(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        mode = item.strip().lower()
        if mode:
            values.append(mode)
    return tuple(values) if values else tuple(fallback)


def _apply_payload(payload: dict) -> None:  # noqa: PLR0915, C901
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
    global PYTHON_QUALITY_RUFF_SCOPE  # noqa: PLW0603
    global PYTHON_QUALITY_DOCSTRING_TARGET_DIRS  # noqa: PLW0603
    global PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS  # noqa: PLW0603
    global PYTHON_QUALITY_PY36_EXTRA_ROOTS  # noqa: PLW0603
    global POLICY_GATE_IMPORT_LINTER_MODES  # noqa: PLW0603
    global POLICY_GATE_BANDIT_MODES  # noqa: PLW0603
    global POLICY_GATE_PIP_AUDIT_MODES  # noqa: PLW0603
    global QUALITY_INVENTORY_OUTPUT_JSON  # noqa: PLW0603
    global QUALITY_INVENTORY_OUTPUT_MD  # noqa: PLW0603
    global QUALITY_INVENTORY_POLICY_MODES  # noqa: PLW0603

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
            DOC_LINKS_DEFAULT_ROOT = normalize_rel_path(raw_root)

    python_quality = payload.get('python_quality')
    if isinstance(python_quality, dict):
        PYTHON_QUALITY_RUFF_SCOPE = _as_string_tuple(
            python_quality.get('ruff_scope'),
            fallback=_DEFAULT_PYTHON_QUALITY_RUFF_SCOPE,
            normalize_paths=True,
        )
        PYTHON_QUALITY_DOCSTRING_TARGET_DIRS = _as_string_tuple(
            python_quality.get('docstring_target_dirs'),
            fallback=_DEFAULT_PYTHON_QUALITY_DOCSTRING_TARGET_DIRS,
            normalize_paths=True,
        )
        PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS = _as_string_tuple(
            python_quality.get('changed_package_roots'),
            fallback=_DEFAULT_PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS,
            normalize_paths=True,
        )
        PYTHON_QUALITY_PY36_EXTRA_ROOTS = _as_string_tuple(
            python_quality.get('py36_extra_roots'),
            fallback=_DEFAULT_PYTHON_QUALITY_PY36_EXTRA_ROOTS,
            normalize_paths=True,
        )

    policy_gates = payload.get('policy_gates')
    if isinstance(policy_gates, dict):
        POLICY_GATE_IMPORT_LINTER_MODES = _as_modes(
            policy_gates.get('import_linter_modes'),
            fallback=_DEFAULT_POLICY_GATE_IMPORT_LINTER_MODES,
        )
        POLICY_GATE_BANDIT_MODES = _as_modes(
            policy_gates.get('bandit_modes'),
            fallback=_DEFAULT_POLICY_GATE_BANDIT_MODES,
        )
        POLICY_GATE_PIP_AUDIT_MODES = _as_modes(
            policy_gates.get('pip_audit_modes'),
            fallback=_DEFAULT_POLICY_GATE_PIP_AUDIT_MODES,
        )

    quality_inventory = payload.get('quality_inventory')
    if isinstance(quality_inventory, dict):
        raw_json = quality_inventory.get('output_json')
        if isinstance(raw_json, str):
            token = normalize_rel_path(raw_json)
            if token:
                QUALITY_INVENTORY_OUTPUT_JSON = token
        raw_md = quality_inventory.get('output_md')
        if isinstance(raw_md, str):
            token = normalize_rel_path(raw_md)
            if token:
                QUALITY_INVENTORY_OUTPUT_MD = token
        QUALITY_INVENTORY_POLICY_MODES = _as_modes(
            quality_inventory.get('policy_modes'),
            fallback=_DEFAULT_QUALITY_INVENTORY_POLICY_MODES,
        )


def _load_policy() -> bool:
    payload = load_toml_policy(
        env_key=LINT_GATES_POLICY_ENV,
        default_rel=LINT_GATES_POLICY_DEFAULT_PATH,
    )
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

PYTHON_QUALITY_RUFF_SCOPE = tuple(_DEFAULT_PYTHON_QUALITY_RUFF_SCOPE)
PYTHON_QUALITY_DOCSTRING_TARGET_DIRS = tuple(_DEFAULT_PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS = tuple(_DEFAULT_PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS)
PYTHON_QUALITY_PY36_EXTRA_ROOTS = tuple(_DEFAULT_PYTHON_QUALITY_PY36_EXTRA_ROOTS)

POLICY_GATE_IMPORT_LINTER_MODES = tuple(_DEFAULT_POLICY_GATE_IMPORT_LINTER_MODES)
POLICY_GATE_BANDIT_MODES = tuple(_DEFAULT_POLICY_GATE_BANDIT_MODES)
POLICY_GATE_PIP_AUDIT_MODES = tuple(_DEFAULT_POLICY_GATE_PIP_AUDIT_MODES)

QUALITY_INVENTORY_OUTPUT_JSON = _DEFAULT_QUALITY_INVENTORY_OUTPUT_JSON
QUALITY_INVENTORY_OUTPUT_MD = _DEFAULT_QUALITY_INVENTORY_OUTPUT_MD
QUALITY_INVENTORY_POLICY_MODES = tuple(_DEFAULT_QUALITY_INVENTORY_POLICY_MODES)

_LINT_POLICY_LOADED = _load_policy()
