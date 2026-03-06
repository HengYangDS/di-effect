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

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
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
    'QUALITY_ADVISORY_DIFF_COVERAGE_JSON',
    'QUALITY_ADVISORY_MODES',
    'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS',
    'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS',
    'QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS',
    'QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS',
    'QUALITY_INVENTORY_COVERAGE_MODES',
    'QUALITY_INVENTORY_OUTPUT_JSON',
    'QUALITY_INVENTORY_OUTPUT_MD',
    'QUALITY_INVENTORY_POLICY_MODES',
    'QUALITY_STRICT_AUDIT_MODES',
    'QUALITY_STRICT_MARKDOWNLINT_CONFIG',
    'QUALITY_STRICT_MARKDOWN_SCOPE',
    'QUALITY_STRICT_MDFORMAT_CONFIG',
    'QUALITY_STRICT_MODES',
    'QUALITY_STRICT_RUFF_CONFIG',
    'QUALITY_STRICT_RUFF_SCOPE',
    'QUALITY_STRICT_VALE_CONFIG',
    'QUALITY_STRICT_VALE_SCOPE',
    'QUALITY_STRICT_WARN_ONLY',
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

_DEFAULT_DOC_CHECKS_CODESPELL_SCOPE = ()
_DEFAULT_DOC_CHECKS_LYCHEE_SCOPE = ()
_DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_ENABLED = False
_DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY = False
_DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS = False

_DEFAULT_DOC_MODULES_DEFAULT_PATHS = ()
_DEFAULT_DOC_MODULES_LOCAL_PREFIXES = ()
_DEFAULT_DOC_MODULES_PLACEHOLDER_MARKERS = ()
_DEFAULT_DOC_MODULES_PLACEHOLDER_TOKENS = ()
_DEFAULT_DOC_MODULES_TOKEN_WRAPPERS = ''  # noqa: S105

_DEFAULT_VALE_DEFAULT_PATHS = ()
_DEFAULT_VALE_DOC_EXTENSIONS = ()
_DEFAULT_VALE_EXCLUDE_PREFIXES = ()
_DEFAULT_VALE_INCLUDE_SSOT_DEFAULT = False
_DEFAULT_VALE_BATCH_SIZE = 1

_DEFAULT_DOC_LINKS_DEFAULT_ROOT = ''

_DEFAULT_PYTHON_QUALITY_RUFF_SCOPE = ()
_DEFAULT_PYTHON_QUALITY_DOCSTRING_TARGET_DIRS = ()
_DEFAULT_PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS = ()
_DEFAULT_PYTHON_QUALITY_PY36_EXTRA_ROOTS = ()

_DEFAULT_POLICY_GATE_IMPORT_LINTER_MODES = ()
_DEFAULT_POLICY_GATE_BANDIT_MODES = ()
_DEFAULT_POLICY_GATE_PIP_AUDIT_MODES = ()

_DEFAULT_QUALITY_INVENTORY_OUTPUT_JSON = ''
_DEFAULT_QUALITY_INVENTORY_OUTPUT_MD = ''
_DEFAULT_QUALITY_INVENTORY_POLICY_MODES = ()
_DEFAULT_QUALITY_INVENTORY_COVERAGE_MODES = ()
_DEFAULT_QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS = 1
_DEFAULT_QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS = 1
_DEFAULT_QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS = ()
_DEFAULT_QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS = ()

_DEFAULT_QUALITY_ADVISORY_MODES = ()
_DEFAULT_QUALITY_ADVISORY_DIFF_COVERAGE_JSON = ''

_DEFAULT_QUALITY_STRICT_MODES = ()
_DEFAULT_QUALITY_STRICT_WARN_ONLY = False
_DEFAULT_QUALITY_STRICT_RUFF_CONFIG = ''
_DEFAULT_QUALITY_STRICT_RUFF_SCOPE = ()
_DEFAULT_QUALITY_STRICT_MARKDOWNLINT_CONFIG = ''
_DEFAULT_QUALITY_STRICT_MDFORMAT_CONFIG = ''
_DEFAULT_QUALITY_STRICT_MARKDOWN_SCOPE = ()
_DEFAULT_QUALITY_STRICT_VALE_CONFIG = ''
_DEFAULT_QUALITY_STRICT_VALE_SCOPE = ()
_DEFAULT_QUALITY_STRICT_AUDIT_MODES = ()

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


def _apply_payload(payload: dict) -> None:  # noqa: PLR0912, PLR0915, C901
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
    global QUALITY_INVENTORY_COVERAGE_MODES  # noqa: PLW0603
    global QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS  # noqa: PLW0603
    global QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS  # noqa: PLW0603
    global QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS  # noqa: PLW0603
    global QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS  # noqa: PLW0603
    global QUALITY_STRICT_AUDIT_MODES  # noqa: PLW0603
    global QUALITY_STRICT_MODES  # noqa: PLW0603
    global QUALITY_STRICT_WARN_ONLY  # noqa: PLW0603
    global QUALITY_STRICT_RUFF_CONFIG  # noqa: PLW0603
    global QUALITY_STRICT_RUFF_SCOPE  # noqa: PLW0603
    global QUALITY_STRICT_MARKDOWNLINT_CONFIG  # noqa: PLW0603
    global QUALITY_STRICT_MDFORMAT_CONFIG  # noqa: PLW0603
    global QUALITY_STRICT_MARKDOWN_SCOPE  # noqa: PLW0603
    global QUALITY_STRICT_VALE_CONFIG  # noqa: PLW0603
    global QUALITY_STRICT_VALE_SCOPE  # noqa: PLW0603
    global QUALITY_ADVISORY_MODES  # noqa: PLW0603
    global QUALITY_ADVISORY_DIFF_COVERAGE_JSON  # noqa: PLW0603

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
        QUALITY_INVENTORY_COVERAGE_MODES = _as_modes(
            quality_inventory.get('coverage_modes'),
            fallback=_DEFAULT_QUALITY_INVENTORY_COVERAGE_MODES,
        )
        QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS = _as_int(
            quality_inventory.get('coverage_max_uncovered_checks'),
            _DEFAULT_QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS,
            minimum=0,
        )
        QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS = _as_int(
            quality_inventory.get('coverage_max_uncovered_runs'),
            _DEFAULT_QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS,
            minimum=0,
        )
        QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS = _as_string_tuple(
            quality_inventory.get('coverage_allowed_uncovered_checks'),
            fallback=_DEFAULT_QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS,
            normalize_paths=True,
        )
        QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS = _as_string_tuple(
            quality_inventory.get('coverage_allowed_uncovered_runs'),
            fallback=_DEFAULT_QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS,
            normalize_paths=True,
        )

    strict_quality = payload.get('strict_quality')
    if isinstance(strict_quality, dict):
        QUALITY_STRICT_AUDIT_MODES = _as_modes(
            strict_quality.get('modes'),
            fallback=_DEFAULT_QUALITY_STRICT_AUDIT_MODES,
        )
        QUALITY_STRICT_MODES = QUALITY_STRICT_AUDIT_MODES
        QUALITY_STRICT_WARN_ONLY = _as_bool(
            strict_quality.get('warn_only'),
            _DEFAULT_QUALITY_STRICT_WARN_ONLY,
        )
        raw_ruff_config = strict_quality.get('ruff_config')
        if isinstance(raw_ruff_config, str):
            token = normalize_rel_path(raw_ruff_config)
            if token:
                QUALITY_STRICT_RUFF_CONFIG = token
        QUALITY_STRICT_RUFF_SCOPE = _as_string_tuple(
            strict_quality.get('ruff_scope'),
            fallback=_DEFAULT_QUALITY_STRICT_RUFF_SCOPE,
            normalize_paths=True,
        )
        raw_markdownlint_config = strict_quality.get('markdownlint_config')
        if isinstance(raw_markdownlint_config, str):
            token = normalize_rel_path(raw_markdownlint_config)
            if token:
                QUALITY_STRICT_MARKDOWNLINT_CONFIG = token
        raw_mdformat_config = strict_quality.get('mdformat_config')
        if isinstance(raw_mdformat_config, str):
            token = normalize_rel_path(raw_mdformat_config)
            if token:
                QUALITY_STRICT_MDFORMAT_CONFIG = token
        QUALITY_STRICT_MARKDOWN_SCOPE = _as_string_tuple(
            strict_quality.get('markdown_scope'),
            fallback=_DEFAULT_QUALITY_STRICT_MARKDOWN_SCOPE,
            normalize_paths=True,
        )
        raw_vale_config = strict_quality.get('vale_config')
        if isinstance(raw_vale_config, str):
            token = normalize_rel_path(raw_vale_config)
            if token:
                QUALITY_STRICT_VALE_CONFIG = token
        QUALITY_STRICT_VALE_SCOPE = _as_string_tuple(
            strict_quality.get('vale_scope'),
            fallback=_DEFAULT_QUALITY_STRICT_VALE_SCOPE,
            normalize_paths=True,
        )

    advisory_quality = payload.get('advisory_quality')
    if isinstance(advisory_quality, dict):
        QUALITY_ADVISORY_MODES = _as_modes(
            advisory_quality.get('modes'),
            fallback=_DEFAULT_QUALITY_ADVISORY_MODES,
        )
        raw_diff_coverage_json = advisory_quality.get('diff_coverage_json')
        if isinstance(raw_diff_coverage_json, str):
            token = normalize_rel_path(raw_diff_coverage_json)
            if token:
                QUALITY_ADVISORY_DIFF_COVERAGE_JSON = token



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
QUALITY_INVENTORY_COVERAGE_MODES = tuple(_DEFAULT_QUALITY_INVENTORY_COVERAGE_MODES)
QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS = (
    _DEFAULT_QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS
)
QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS = (
    _DEFAULT_QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS
)
QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS = tuple(
    _DEFAULT_QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS
)
QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS = tuple(
    _DEFAULT_QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS
)

QUALITY_STRICT_AUDIT_MODES = tuple(_DEFAULT_QUALITY_STRICT_AUDIT_MODES)
QUALITY_STRICT_MODES = QUALITY_STRICT_AUDIT_MODES
QUALITY_STRICT_WARN_ONLY = _DEFAULT_QUALITY_STRICT_WARN_ONLY
QUALITY_STRICT_RUFF_CONFIG = _DEFAULT_QUALITY_STRICT_RUFF_CONFIG
QUALITY_STRICT_RUFF_SCOPE = tuple(_DEFAULT_QUALITY_STRICT_RUFF_SCOPE)
QUALITY_STRICT_MARKDOWNLINT_CONFIG = _DEFAULT_QUALITY_STRICT_MARKDOWNLINT_CONFIG
QUALITY_STRICT_MDFORMAT_CONFIG = _DEFAULT_QUALITY_STRICT_MDFORMAT_CONFIG
QUALITY_STRICT_MARKDOWN_SCOPE = tuple(_DEFAULT_QUALITY_STRICT_MARKDOWN_SCOPE)
QUALITY_STRICT_VALE_CONFIG = _DEFAULT_QUALITY_STRICT_VALE_CONFIG
QUALITY_STRICT_VALE_SCOPE = tuple(_DEFAULT_QUALITY_STRICT_VALE_SCOPE)

QUALITY_ADVISORY_MODES = tuple(_DEFAULT_QUALITY_ADVISORY_MODES)
QUALITY_ADVISORY_DIFF_COVERAGE_JSON = _DEFAULT_QUALITY_ADVISORY_DIFF_COVERAGE_JSON

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(default_rel=LINT_GATES_POLICY_DEFAULT_PATH)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_DOC_CHECKS_CODESPELL_SCOPE = DOC_CHECKS_CODESPELL_SCOPE
_DEFAULT_DOC_CHECKS_LYCHEE_SCOPE = DOC_CHECKS_LYCHEE_SCOPE
_DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_ENABLED = DOC_CHECKS_LOCAL_ANCHORS_ENABLED
_DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY = DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY
_DEFAULT_DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS = DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS
_DEFAULT_DOC_MODULES_DEFAULT_PATHS = DOC_MODULES_DEFAULT_PATHS
_DEFAULT_DOC_MODULES_LOCAL_PREFIXES = DOC_MODULES_LOCAL_PREFIXES
_DEFAULT_DOC_MODULES_PLACEHOLDER_MARKERS = DOC_MODULES_PLACEHOLDER_MARKERS
_DEFAULT_DOC_MODULES_PLACEHOLDER_TOKENS = DOC_MODULES_PLACEHOLDER_TOKENS
_DEFAULT_DOC_MODULES_TOKEN_WRAPPERS = DOC_MODULES_TOKEN_WRAPPERS
_DEFAULT_VALE_DEFAULT_PATHS = VALE_DEFAULT_PATHS
_DEFAULT_VALE_DOC_EXTENSIONS = VALE_DOC_EXTENSIONS
_DEFAULT_VALE_EXCLUDE_PREFIXES = VALE_EXCLUDE_PREFIXES
_DEFAULT_VALE_INCLUDE_SSOT_DEFAULT = VALE_INCLUDE_SSOT_DEFAULT
_DEFAULT_VALE_BATCH_SIZE = VALE_BATCH_SIZE
_DEFAULT_DOC_LINKS_DEFAULT_ROOT = DOC_LINKS_DEFAULT_ROOT
_DEFAULT_PYTHON_QUALITY_RUFF_SCOPE = PYTHON_QUALITY_RUFF_SCOPE
_DEFAULT_PYTHON_QUALITY_DOCSTRING_TARGET_DIRS = PYTHON_QUALITY_DOCSTRING_TARGET_DIRS
_DEFAULT_PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS = PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS
_DEFAULT_PYTHON_QUALITY_PY36_EXTRA_ROOTS = PYTHON_QUALITY_PY36_EXTRA_ROOTS
_DEFAULT_POLICY_GATE_IMPORT_LINTER_MODES = POLICY_GATE_IMPORT_LINTER_MODES
_DEFAULT_POLICY_GATE_BANDIT_MODES = POLICY_GATE_BANDIT_MODES
_DEFAULT_POLICY_GATE_PIP_AUDIT_MODES = POLICY_GATE_PIP_AUDIT_MODES
_DEFAULT_QUALITY_INVENTORY_OUTPUT_JSON = QUALITY_INVENTORY_OUTPUT_JSON
_DEFAULT_QUALITY_INVENTORY_OUTPUT_MD = QUALITY_INVENTORY_OUTPUT_MD
_DEFAULT_QUALITY_INVENTORY_POLICY_MODES = QUALITY_INVENTORY_POLICY_MODES
_DEFAULT_QUALITY_INVENTORY_COVERAGE_MODES = QUALITY_INVENTORY_COVERAGE_MODES
_DEFAULT_QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS = QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS
_DEFAULT_QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS = QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS
_DEFAULT_QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS = (
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS
)
_DEFAULT_QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS = (
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS
)
_DEFAULT_QUALITY_STRICT_AUDIT_MODES = QUALITY_STRICT_AUDIT_MODES
_DEFAULT_QUALITY_STRICT_WARN_ONLY = QUALITY_STRICT_WARN_ONLY
_DEFAULT_QUALITY_STRICT_RUFF_CONFIG = QUALITY_STRICT_RUFF_CONFIG
_DEFAULT_QUALITY_STRICT_RUFF_SCOPE = QUALITY_STRICT_RUFF_SCOPE
_DEFAULT_QUALITY_STRICT_MARKDOWNLINT_CONFIG = QUALITY_STRICT_MARKDOWNLINT_CONFIG
_DEFAULT_QUALITY_STRICT_MDFORMAT_CONFIG = QUALITY_STRICT_MDFORMAT_CONFIG
_DEFAULT_QUALITY_STRICT_MARKDOWN_SCOPE = QUALITY_STRICT_MARKDOWN_SCOPE
_DEFAULT_QUALITY_STRICT_VALE_CONFIG = QUALITY_STRICT_VALE_CONFIG
_DEFAULT_QUALITY_STRICT_VALE_SCOPE = QUALITY_STRICT_VALE_SCOPE
_DEFAULT_QUALITY_ADVISORY_MODES = QUALITY_ADVISORY_MODES
_DEFAULT_QUALITY_ADVISORY_DIFF_COVERAGE_JSON = QUALITY_ADVISORY_DIFF_COVERAGE_JSON

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(env_key=LINT_GATES_POLICY_ENV)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)

_LINT_POLICY_LOADED = _DEFAULT_POLICY_PAYLOAD is not None
