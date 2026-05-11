"""Shared lint/doc gate policy loaded from repository config.

Responsibility: Centralize scope and strictness defaults for lint/doc workflows.
Usage: Import constants in scripts to avoid duplicated hardcoded defaults.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import Dict
from typing import Mapping
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_scalar import require_bool_like

# ============================================================================
# Types and Constants
# ============================================================================

LINT_GATES_POLICY_ENV = 'DI_EFFECT_LINT_GATES_POLICY_PATH'
LINT_GATES_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/lint_gates.toml')
LINT_GATES_POLICY_PATH = LINT_GATES_POLICY_DEFAULT_PATH.as_posix()

if TYPE_CHECKING:
    DOC_CHECKS_CODESPELL_SCOPE: Tuple[str, ...]
    DOC_CHECKS_LYCHEE_SCOPE: Tuple[str, ...]
    DOC_CHECKS_LOCAL_ANCHORS_ENABLED: bool
    DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY: bool
    DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS: bool
    DOC_MODULES_DEFAULT_PATHS: Tuple[str, ...]
    DOC_MODULES_LOCAL_PREFIXES: Tuple[str, ...]
    DOC_MODULES_EXTRA_SURFACE_FILENAMES: Tuple[str, ...]
    DOC_MODULES_EXTRA_SURFACE_EXTENSIONS: Tuple[str, ...]
    DOC_MODULES_EXCLUDE_PREFIXES: Tuple[str, ...]
    DOC_MODULES_EXCLUDE_FILENAMES: Tuple[str, ...]
    DOC_MODULES_NONCANONICAL_COMMAND_PATH_ALLOWLIST: Tuple[str, ...]
    DOC_MODULES_NONCANONICAL_COMMAND_PATH_ROOTS: Tuple[Tuple[str, str], ...]
    DOC_MODULES_PLACEHOLDER_MARKERS: Tuple[str, ...]
    DOC_MODULES_PLACEHOLDER_TOKENS: Tuple[str, ...]
    DOC_MODULES_TOKEN_WRAPPERS: str
    VALE_DEFAULT_PATHS: Tuple[str, ...]
    VALE_DOC_EXTENSIONS: Tuple[str, ...]
    VALE_EXCLUDE_PREFIXES: Tuple[str, ...]
    VALE_INCLUDE_SSOT_DEFAULT: bool
    VALE_BATCH_SIZE: int
    DOC_LINKS_DEFAULT_ROOT: str
    PYTHON_QUALITY_RUFF_SCOPE: Tuple[str, ...]
    PYTHON_QUALITY_DOCSTRING_TARGET_DIRS: Tuple[str, ...]
    PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS: Tuple[str, ...]
    PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS: Tuple[str, ...]
    PYTHON_QUALITY_PY36_EXTRA_ROOTS: Tuple[str, ...]
    POLICY_GATE_IMPORT_LINTER_MODES: Tuple[str, ...]
    POLICY_GATE_DEPTRY_MODES: Tuple[str, ...]
    POLICY_GATE_BANDIT_MODES: Tuple[str, ...]
    POLICY_GATE_PIP_AUDIT_MODES: Tuple[str, ...]
    QUALITY_INVENTORY_OUTPUT_JSON: str
    QUALITY_INVENTORY_OUTPUT_MD: str
    QUALITY_INVENTORY_POLICY_MODES: Tuple[str, ...]
    QUALITY_INVENTORY_COVERAGE_MODES: Tuple[str, ...]
    QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS: int
    QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS: int
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS: Tuple[str, ...]
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS: Tuple[str, ...]
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS: Tuple[str, ...]
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS: Tuple[str, ...]
    QUALITY_STRICT_AUDIT_MODES: Tuple[str, ...]
    QUALITY_STRICT_MODES: Tuple[str, ...]
    QUALITY_STRICT_RUFF_CONFIG: str
    QUALITY_STRICT_RUFF_SCOPE: Tuple[str, ...]
    QUALITY_STRICT_MARKDOWNLINT_CONFIG: str
    QUALITY_STRICT_MDFORMAT_CONFIG: str
    QUALITY_STRICT_MARKDOWN_SCOPE: Tuple[str, ...]
    QUALITY_STRICT_VALE_CONFIG: str
    QUALITY_STRICT_VALE_SCOPE: Tuple[str, ...]
    QUALITY_ADVISORY_MODES: Tuple[str, ...]
    QUALITY_ADVISORY_DIFF_COVERAGE_JSON: str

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


def _as_command_path_roots(raw: object) -> Tuple[Tuple[str, str], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    roots = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[table], got {type(item).__name__}')
        row = cast(Mapping[str, object], item)
        path_prefix = row.get('path_prefix')
        module_prefix = row.get('module_prefix')
        if not isinstance(path_prefix, str) or not isinstance(module_prefix, str):
            raise TypeError('Expected command path root path_prefix/module_prefix strings')
        normalized_path = _normalize_prefix(path_prefix)
        normalized_module = module_prefix.strip()
        if normalized_path and normalized_module:
            roots.append((normalized_path, normalized_module))
    return tuple(roots)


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


def _doc_policy_constants(payload: dict) -> Dict[str, object]:
    doc_checks = payload['doc_checks']
    doc_modules = payload['doc_modules']
    vale = payload['vale']
    doc_links = payload['doc_links']

    raw_wrappers = doc_modules['token_wrappers']
    if not isinstance(raw_wrappers, str):
        raise TypeError(
            f'Expected doc_modules.token_wrappers str, got {type(raw_wrappers).__name__}'
        )

    return {
        'DOC_CHECKS_CODESPELL_SCOPE': _as_string_tuple(
            doc_checks['codespell_scope'],
            normalize_paths=True,
        ),
        'DOC_CHECKS_LYCHEE_SCOPE': _as_string_tuple(
            doc_checks['lychee_scope'],
            normalize_paths=True,
        ),
        'DOC_CHECKS_LOCAL_ANCHORS_ENABLED': require_bool_like(doc_checks['local_anchors_enabled']),
        'DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY': require_bool_like(
            doc_checks['local_anchors_file_only']
        ),
        'DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS': require_bool_like(
            doc_checks['local_anchors_include_fragments']
        ),
        'DOC_MODULES_DEFAULT_PATHS': _as_string_tuple(
            doc_modules['default_paths'],
            normalize_paths=True,
        ),
        'DOC_MODULES_LOCAL_PREFIXES': _as_string_tuple(doc_modules['local_prefixes']),
        'DOC_MODULES_EXTRA_SURFACE_FILENAMES': _as_string_tuple(
            doc_modules['extra_surface_filenames']
        ),
        'DOC_MODULES_EXTRA_SURFACE_EXTENSIONS': _as_extensions(
            doc_modules['extra_surface_extensions']
        ),
        'DOC_MODULES_EXCLUDE_PREFIXES': _as_string_tuple(
            doc_modules['exclude_prefixes'],
            normalize_paths=True,
        ),
        'DOC_MODULES_EXCLUDE_FILENAMES': _as_string_tuple(doc_modules['exclude_filenames']),
        'DOC_MODULES_NONCANONICAL_COMMAND_PATH_ALLOWLIST': _as_string_tuple(
            doc_modules.get('noncanonical_command_path_allowlist', []),
            normalize_paths=True,
        ),
        'DOC_MODULES_NONCANONICAL_COMMAND_PATH_ROOTS': _as_command_path_roots(
            doc_modules.get('noncanonical_command_path_roots', [])
        ),
        'DOC_MODULES_PLACEHOLDER_MARKERS': _as_string_tuple(doc_modules['placeholder_markers']),
        'DOC_MODULES_PLACEHOLDER_TOKENS': _as_string_tuple(doc_modules['placeholder_tokens']),
        'DOC_MODULES_TOKEN_WRAPPERS': raw_wrappers.strip(),
        'VALE_DEFAULT_PATHS': _as_string_tuple(
            vale['default_paths'],
            normalize_paths=True,
        ),
        'VALE_DOC_EXTENSIONS': _as_extensions(vale['doc_extensions']),
        'VALE_EXCLUDE_PREFIXES': _as_string_tuple(vale['exclude_prefixes']),
        'VALE_INCLUDE_SSOT_DEFAULT': require_bool_like(vale['include_ssot_default']),
        'VALE_BATCH_SIZE': _as_int(vale['batch_size']),
        'DOC_LINKS_DEFAULT_ROOT': _as_rel_path(
            doc_links['default_root'],
            field='doc_links.default_root',
        ),
    }


def _python_policy_constants(payload: dict) -> Dict[str, object]:
    python_quality = payload['python_quality']
    ruff_scope = _as_string_tuple(python_quality['ruff_scope'], normalize_paths=True)
    docstring_targets = _as_string_tuple(
        python_quality['docstring_target_dirs'],
        normalize_paths=True,
    )
    docstring_coverage_targets = _as_string_tuple(
        python_quality['docstring_coverage_target_dirs'],
        normalize_paths=True,
    )
    _validate_python_quality_scopes(
        ruff_scope=ruff_scope,
        docstring_targets=docstring_targets,
        docstring_coverage_targets=docstring_coverage_targets,
    )
    return {
        'PYTHON_QUALITY_RUFF_SCOPE': ruff_scope,
        'PYTHON_QUALITY_DOCSTRING_TARGET_DIRS': docstring_targets,
        'PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS': docstring_coverage_targets,
        'PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS': _as_string_tuple(
            python_quality['changed_package_roots'],
            normalize_paths=True,
        ),
        'PYTHON_QUALITY_PY36_EXTRA_ROOTS': _as_string_tuple(
            python_quality['py36_extra_roots'],
            normalize_paths=True,
        ),
    }


def _validate_python_quality_scopes(
    *,
    ruff_scope: Tuple[str, ...],
    docstring_targets: Tuple[str, ...],
    docstring_coverage_targets: Tuple[str, ...],
) -> None:
    if not docstring_targets:
        raise ValueError('python_quality.docstring_target_dirs must not be empty')
    if not docstring_coverage_targets:
        raise ValueError('python_quality.docstring_coverage_target_dirs must not be empty')
    missing_from_ruff = _roots_not_covered(docstring_targets, ruff_scope)
    if missing_from_ruff:
        message = 'python_quality.ruff_scope must cover docstring_target_dirs: {}'.format(
            ', '.join(missing_from_ruff)
        )
        raise ValueError(message)
    coverage_outside_signature = _roots_not_covered(
        docstring_coverage_targets,
        docstring_targets,
    )
    if coverage_outside_signature:
        message = (
            'python_quality.docstring_coverage_target_dirs must be within '
            'docstring_target_dirs: {}'.format(', '.join(coverage_outside_signature))
        )
        raise ValueError(message)


def _roots_not_covered(children: Tuple[str, ...], parents: Tuple[str, ...]) -> Tuple[str, ...]:
    return tuple(child for child in children if not _root_is_covered(child, parents))


def _root_is_covered(child: str, parents: Tuple[str, ...]) -> bool:
    return any(child == parent or child.startswith(parent.rstrip('/') + '/') for parent in parents)


def _quality_policy_constants(payload: dict) -> Dict[str, object]:
    policy_gates = payload['policy_gates']
    quality_inventory = payload['quality_inventory']
    strict_quality = payload['strict_quality']
    advisory_quality = payload['advisory_quality']

    strict_modes = _as_modes(strict_quality['modes'])
    strict_audit_modes = _as_modes(strict_quality['audit_modes'])

    return {
        'POLICY_GATE_IMPORT_LINTER_MODES': _as_modes(policy_gates['import_linter_modes']),
        'POLICY_GATE_DEPTRY_MODES': _as_modes(policy_gates['deptry_modes']),
        'POLICY_GATE_BANDIT_MODES': _as_modes(policy_gates['bandit_modes']),
        'POLICY_GATE_PIP_AUDIT_MODES': _as_modes(policy_gates['pip_audit_modes']),
        'QUALITY_INVENTORY_OUTPUT_JSON': _as_rel_path(
            quality_inventory['output_json'],
            field='quality_inventory.output_json',
        ),
        'QUALITY_INVENTORY_OUTPUT_MD': _as_rel_path(
            quality_inventory['output_md'],
            field='quality_inventory.output_md',
        ),
        'QUALITY_INVENTORY_POLICY_MODES': _as_modes(quality_inventory['policy_modes']),
        'QUALITY_INVENTORY_COVERAGE_MODES': _as_modes(quality_inventory['coverage_modes']),
        'QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS': _as_int(
            quality_inventory['coverage_max_uncovered_checks'],
            minimum=0,
        ),
        'QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS': _as_int(
            quality_inventory['coverage_max_uncovered_runs'],
            minimum=0,
        ),
        'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS': _as_string_tuple(
            quality_inventory['coverage_allowed_uncovered_checks'],
            normalize_paths=True,
        ),
        'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS': _as_string_tuple(
            quality_inventory['coverage_allowed_uncovered_check_groups']
        ),
        'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS': _as_string_tuple(
            quality_inventory['coverage_allowed_uncovered_runs'],
            normalize_paths=True,
        ),
        'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS': _as_string_tuple(
            quality_inventory['coverage_allowed_uncovered_run_groups']
        ),
        'QUALITY_STRICT_AUDIT_MODES': strict_audit_modes,
        'QUALITY_STRICT_MODES': strict_modes,
        'QUALITY_STRICT_RUFF_CONFIG': _as_rel_path(
            strict_quality['ruff_config'],
            field='strict_quality.ruff_config',
        ),
        'QUALITY_STRICT_RUFF_SCOPE': _as_string_tuple(
            strict_quality['ruff_scope'],
            normalize_paths=True,
        ),
        'QUALITY_STRICT_MARKDOWNLINT_CONFIG': _as_rel_path(
            strict_quality['markdownlint_config'],
            field='strict_quality.markdownlint_config',
        ),
        'QUALITY_STRICT_MDFORMAT_CONFIG': _as_rel_path(
            strict_quality['mdformat_config'],
            field='strict_quality.mdformat_config',
        ),
        'QUALITY_STRICT_MARKDOWN_SCOPE': _as_string_tuple(
            strict_quality['markdown_scope'],
            normalize_paths=True,
        ),
        'QUALITY_STRICT_VALE_CONFIG': _as_rel_path(
            strict_quality['vale_config'],
            field='strict_quality.vale_config',
        ),
        'QUALITY_STRICT_VALE_SCOPE': _as_string_tuple(
            strict_quality['vale_scope'],
            normalize_paths=True,
        ),
        'QUALITY_ADVISORY_MODES': _as_modes(advisory_quality['modes']),
        'QUALITY_ADVISORY_DIFF_COVERAGE_JSON': _as_rel_path(
            advisory_quality['diff_coverage_json'],
            field='advisory_quality.diff_coverage_json',
        ),
    }


def _policy_constants(payload: dict) -> Dict[str, object]:
    constants: Dict[str, object] = {}
    constants.update(_doc_policy_constants(payload))
    constants.update(_python_policy_constants(payload))
    constants.update(_quality_policy_constants(payload))
    return constants


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=LINT_GATES_POLICY_ENV,
    default_rel=LINT_GATES_POLICY_DEFAULT_PATH,
)
_POLICY_CONSTANTS = _policy_constants(_POLICY_PAYLOAD)
for _policy_name, _policy_value in _POLICY_CONSTANTS.items():
    globals()[_policy_name] = _policy_value
