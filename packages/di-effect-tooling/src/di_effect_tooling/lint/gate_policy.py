"""Shared lint/doc gate policy loaded from repository config.

Responsibility: Centralize scope and strictness defaults for lint/doc scripts.
Usage: Import constants in scripts to avoid duplicated hardcoded defaults.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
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
    'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS',
    'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS',
    'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS',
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

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_prefix(value: str) -> str:
    return value.replace('\\', '/').strip()


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else _normalize_prefix(item)
        if token:
            values.append(token)
    return tuple(values)


def _as_bool(raw: object) -> bool:
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        token = raw.strip().lower()
        if token in {'1', 'true', 'yes', 'y', 'on'}:
            return True
        if token in {'0', 'false', 'no', 'n', 'off'}:
            return False
    raise TypeError(f'Expected bool-like value, got {raw!r}')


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


def _as_extensions(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    items = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip().lower()
        if not token:
            continue
        if not token.startswith('.'):
            token = '.' + token
        items.append(token)
    return tuple(items)


def _as_modes(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        mode = item.strip().lower()
        if mode:
            values.append(mode)
    return tuple(values)


def _as_rel_path(raw: object, *, field: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    return normalize_rel_path(raw)


def _apply_payload(payload: dict) -> None:  # noqa: PLR0915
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
    global QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS  # noqa: PLW0603
    global QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS  # noqa: PLW0603
    global QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS  # noqa: PLW0603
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

    doc_checks = payload['doc_checks']
    DOC_CHECKS_CODESPELL_SCOPE = _as_string_tuple(
        doc_checks['codespell_scope'],
        normalize_paths=True,
    )
    DOC_CHECKS_LYCHEE_SCOPE = _as_string_tuple(
        doc_checks['lychee_scope'],
        normalize_paths=True,
    )
    DOC_CHECKS_LOCAL_ANCHORS_ENABLED = _as_bool(doc_checks['local_anchors_enabled'])
    DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY = _as_bool(doc_checks['local_anchors_file_only'])
    DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS = _as_bool(
        doc_checks['local_anchors_include_fragments']
    )

    doc_modules = payload['doc_modules']
    DOC_MODULES_DEFAULT_PATHS = _as_string_tuple(
        doc_modules['default_paths'],
        normalize_paths=True,
    )
    DOC_MODULES_LOCAL_PREFIXES = _as_string_tuple(doc_modules['local_prefixes'])
    DOC_MODULES_PLACEHOLDER_MARKERS = _as_string_tuple(doc_modules['placeholder_markers'])
    DOC_MODULES_PLACEHOLDER_TOKENS = _as_string_tuple(doc_modules['placeholder_tokens'])
    raw_wrappers = doc_modules['token_wrappers']
    if not isinstance(raw_wrappers, str):
        raise TypeError(
            f'Expected doc_modules.token_wrappers str, got {type(raw_wrappers).__name__}'
        )
    DOC_MODULES_TOKEN_WRAPPERS = raw_wrappers.strip()

    vale = payload['vale']
    VALE_DEFAULT_PATHS = _as_string_tuple(
        vale['default_paths'],
        normalize_paths=True,
    )
    VALE_DOC_EXTENSIONS = _as_extensions(vale['doc_extensions'])
    VALE_EXCLUDE_PREFIXES = _as_string_tuple(vale['exclude_prefixes'])
    VALE_INCLUDE_SSOT_DEFAULT = _as_bool(vale['include_ssot_default'])
    VALE_BATCH_SIZE = _as_int(vale['batch_size'])

    doc_links = payload['doc_links']
    DOC_LINKS_DEFAULT_ROOT = _as_rel_path(doc_links['default_root'], field='doc_links.default_root')

    python_quality = payload['python_quality']
    PYTHON_QUALITY_RUFF_SCOPE = _as_string_tuple(
        python_quality['ruff_scope'],
        normalize_paths=True,
    )
    PYTHON_QUALITY_DOCSTRING_TARGET_DIRS = _as_string_tuple(
        python_quality['docstring_target_dirs'],
        normalize_paths=True,
    )
    PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS = _as_string_tuple(
        python_quality['changed_package_roots'],
        normalize_paths=True,
    )
    PYTHON_QUALITY_PY36_EXTRA_ROOTS = _as_string_tuple(
        python_quality['py36_extra_roots'],
        normalize_paths=True,
    )

    policy_gates = payload['policy_gates']
    POLICY_GATE_IMPORT_LINTER_MODES = _as_modes(policy_gates['import_linter_modes'])
    POLICY_GATE_BANDIT_MODES = _as_modes(policy_gates['bandit_modes'])
    POLICY_GATE_PIP_AUDIT_MODES = _as_modes(policy_gates['pip_audit_modes'])

    quality_inventory = payload['quality_inventory']
    QUALITY_INVENTORY_OUTPUT_JSON = _as_rel_path(
        quality_inventory['output_json'],
        field='quality_inventory.output_json',
    )
    QUALITY_INVENTORY_OUTPUT_MD = _as_rel_path(
        quality_inventory['output_md'],
        field='quality_inventory.output_md',
    )
    QUALITY_INVENTORY_POLICY_MODES = _as_modes(quality_inventory['policy_modes'])
    QUALITY_INVENTORY_COVERAGE_MODES = _as_modes(quality_inventory['coverage_modes'])
    QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS = _as_int(
        quality_inventory['coverage_max_uncovered_checks'],
        minimum=0,
    )
    QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS = _as_int(
        quality_inventory['coverage_max_uncovered_runs'],
        minimum=0,
    )
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS = _as_string_tuple(
        quality_inventory['coverage_allowed_uncovered_checks'],
        normalize_paths=True,
    )
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS = _as_string_tuple(
        quality_inventory['coverage_allowed_uncovered_check_groups']
    )
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS = _as_string_tuple(
        quality_inventory['coverage_allowed_uncovered_runs'],
        normalize_paths=True,
    )
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS = _as_string_tuple(
        quality_inventory['coverage_allowed_uncovered_run_groups']
    )

    strict_quality = payload['strict_quality']
    QUALITY_STRICT_AUDIT_MODES = _as_modes(strict_quality['modes'])
    QUALITY_STRICT_MODES = QUALITY_STRICT_AUDIT_MODES
    QUALITY_STRICT_WARN_ONLY = _as_bool(strict_quality['warn_only'])
    QUALITY_STRICT_RUFF_CONFIG = _as_rel_path(
        strict_quality['ruff_config'],
        field='strict_quality.ruff_config',
    )
    QUALITY_STRICT_RUFF_SCOPE = _as_string_tuple(
        strict_quality['ruff_scope'],
        normalize_paths=True,
    )
    QUALITY_STRICT_MARKDOWNLINT_CONFIG = _as_rel_path(
        strict_quality['markdownlint_config'],
        field='strict_quality.markdownlint_config',
    )
    QUALITY_STRICT_MDFORMAT_CONFIG = _as_rel_path(
        strict_quality['mdformat_config'],
        field='strict_quality.mdformat_config',
    )
    QUALITY_STRICT_MARKDOWN_SCOPE = _as_string_tuple(
        strict_quality['markdown_scope'],
        normalize_paths=True,
    )
    QUALITY_STRICT_VALE_CONFIG = _as_rel_path(
        strict_quality['vale_config'],
        field='strict_quality.vale_config',
    )
    QUALITY_STRICT_VALE_SCOPE = _as_string_tuple(
        strict_quality['vale_scope'],
        normalize_paths=True,
    )

    advisory_quality = payload['advisory_quality']
    QUALITY_ADVISORY_MODES = _as_modes(advisory_quality['modes'])
    QUALITY_ADVISORY_DIFF_COVERAGE_JSON = _as_rel_path(
        advisory_quality['diff_coverage_json'],
        field='advisory_quality.diff_coverage_json',
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=LINT_GATES_POLICY_ENV,
    default_rel=LINT_GATES_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)

_LINT_POLICY_LOADED = True
