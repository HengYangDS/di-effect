"""Shared lint/doc gate policy loaded from repository config.

Responsibility: Centralize scope and strictness defaults for lint/doc workflows.
Usage: Import constants in scripts to avoid duplicated hardcoded defaults.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING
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
    DOC_CHECKS_CODESPELL_SCOPE: tuple[str, ...]
    DOC_CHECKS_LYCHEE_SCOPE: tuple[str, ...]
    DOC_CHECKS_LOCAL_ANCHORS_ENABLED: bool
    DOC_MODULES_DEFAULT_PATHS: tuple[str, ...]
    DOC_MODULES_LOCAL_PREFIXES: tuple[str, ...]
    DOC_MODULES_EXTRA_SURFACE_FILENAMES: tuple[str, ...]
    DOC_MODULES_EXTRA_SURFACE_EXTENSIONS: tuple[str, ...]
    DOC_MODULES_EXCLUDE_PREFIXES: tuple[str, ...]
    DOC_MODULES_EXCLUDE_FILENAMES: tuple[str, ...]
    DOC_MODULES_NONCANONICAL_COMMAND_PATH_ALLOWLIST: tuple[str, ...]
    DOC_MODULES_NONCANONICAL_COMMAND_PATH_ROOTS: tuple[tuple[str, str], ...]
    DOC_MODULES_PLACEHOLDER_MARKERS: tuple[str, ...]
    DOC_MODULES_PLACEHOLDER_TOKENS: tuple[str, ...]
    DOC_MODULES_TOKEN_WRAPPERS: str
    VALE_DEFAULT_PATHS: tuple[str, ...]
    VALE_DOC_EXTENSIONS: tuple[str, ...]
    VALE_EXCLUDE_PREFIXES: tuple[str, ...]
    VALE_INCLUDE_SSOT_DEFAULT: bool
    VALE_BATCH_SIZE: int
    DOC_LINKS_DEFAULT_ROOT: str
    PYTHON_QUALITY_RUFF_SCOPE: tuple[str, ...]
    PYTHON_QUALITY_DOCSTRING_TARGET_DIRS: tuple[str, ...]
    PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS: tuple[str, ...]
    PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS: tuple[str, ...]
    POLICY_GATE_IMPORT_LINTER_MODES: tuple[str, ...]
    POLICY_GATE_DEPTRY_MODES: tuple[str, ...]
    POLICY_GATE_BANDIT_MODES: tuple[str, ...]
    POLICY_GATE_PIP_AUDIT_MODES: tuple[str, ...]
    QUALITY_INVENTORY_OUTPUT_JSON: str
    QUALITY_INVENTORY_OUTPUT_MD: str
    QUALITY_INVENTORY_POLICY_MODES: tuple[str, ...]
    QUALITY_INVENTORY_COVERAGE_MODES: tuple[str, ...]
    QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS: int
    QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS: int
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS: tuple[str, ...]
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS: tuple[str, ...]
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS: tuple[str, ...]
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS: tuple[str, ...]
    QUALITY_STRICT_AUDIT_MODES: tuple[str, ...]
    QUALITY_STRICT_MODES: tuple[str, ...]
    QUALITY_STRICT_RUFF_CONFIG: str
    QUALITY_STRICT_RUFF_SCOPE: tuple[str, ...]
    QUALITY_STRICT_RUFF_ADVISORY_RULES: tuple[str, ...]
    QUALITY_STRICT_RUFF_ADVISORY_OUTPUT_FILE: str
    QUALITY_STRICT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE: str
    QUALITY_STRICT_RUFF_ADVISORY_BUDGET_TOTAL: int
    QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE: tuple[tuple[str, int], ...]
    QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT: tuple[tuple[str, int], ...]
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES: tuple[str, ...]
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE: str
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE: str
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL: int
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE: tuple[tuple[str, int], ...]
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT: tuple[tuple[str, int], ...]
    QUALITY_STRICT_MARKDOWNLINT_CONFIG: str
    QUALITY_STRICT_MDFORMAT_CONFIG: str
    QUALITY_STRICT_MARKDOWN_SCOPE: tuple[str, ...]
    QUALITY_STRICT_VALE_CONFIG: str
    QUALITY_STRICT_VALE_SCOPE: tuple[str, ...]
    QUALITY_ADVISORY_MODES: tuple[str, ...]
    QUALITY_ADVISORY_DIFF_COVERAGE_JSON: str

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_prefix(value: str) -> str:
    return value.replace('\\', '/').strip()


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> tuple[str, ...]:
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


def _as_extensions(raw: object) -> tuple[str, ...]:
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


def _as_command_path_roots(raw: object) -> tuple[tuple[str, str], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    roots = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[table], got {type(item).__name__}')
        row = cast('Mapping[str, object]', item)
        path_prefix = row.get('path_prefix')
        module_prefix = row.get('module_prefix')
        if not isinstance(path_prefix, str) or not isinstance(module_prefix, str):
            raise TypeError('Expected command path root path_prefix/module_prefix strings')
        normalized_path = _normalize_prefix(path_prefix)
        normalized_module = module_prefix.strip()
        if normalized_path and normalized_module:
            roots.append((normalized_path, normalized_module))
    return tuple(roots)


def _as_named_int_rows(
    raw: object,
    *,
    name_field: str,
    field: str,
    normalize_name: Callable[[str], str],
) -> tuple[tuple[str, int], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list, got {type(raw).__name__}')
    rows = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected {field} list[table], got {type(item).__name__}')
        row = cast('Mapping[str, object]', item)
        raw_name = row.get(name_field)
        if not isinstance(raw_name, str):
            raise TypeError(f'Expected {field}.{name_field} str')
        name = normalize_name(raw_name)
        if not name:
            raise ValueError(f'Expected non-empty {field}.{name_field}')
        if name in seen:
            raise ValueError(f'Duplicate {field}.{name_field}: {name}')
        rows.append((name, _as_int(row.get('max'), minimum=0)))
        seen.add(name)
    return tuple(rows)


def _as_modes(raw: object) -> tuple[str, ...]:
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


def _doc_policy_constants(payload: dict) -> dict[str, object]:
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


def _python_policy_constants(payload: dict) -> dict[str, object]:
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
    }


def _validate_python_quality_scopes(
    *,
    ruff_scope: tuple[str, ...],
    docstring_targets: tuple[str, ...],
    docstring_coverage_targets: tuple[str, ...],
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


def _roots_not_covered(children: tuple[str, ...], parents: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(child for child in children if not _root_is_covered(child, parents))


def _root_is_covered(child: str, parents: tuple[str, ...]) -> bool:
    return any(child == parent or child.startswith(parent.rstrip('/') + '/') for parent in parents)


def _quality_policy_constants(payload: dict) -> dict[str, object]:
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
        'QUALITY_STRICT_RUFF_ADVISORY_RULES': _as_string_tuple(
            strict_quality['ruff_advisory_rules']
        ),
        'QUALITY_STRICT_RUFF_ADVISORY_OUTPUT_FILE': _as_rel_path(
            strict_quality['ruff_advisory_output_file'],
            field='strict_quality.ruff_advisory_output_file',
        ),
        'QUALITY_STRICT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE': _as_rel_path(
            strict_quality['ruff_advisory_summary_output_file'],
            field='strict_quality.ruff_advisory_summary_output_file',
        ),
        'QUALITY_STRICT_RUFF_ADVISORY_BUDGET_TOTAL': _as_int(
            strict_quality['ruff_advisory_budget_total'],
            minimum=0,
        ),
        'QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE': _as_named_int_rows(
            strict_quality['ruff_advisory_budget_by_rule'],
            name_field='rule',
            field='strict_quality.ruff_advisory_budget_by_rule',
            normalize_name=lambda value: value.strip().upper(),
        ),
        'QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT': _as_named_int_rows(
            strict_quality['ruff_advisory_budget_by_path_root'],
            name_field='path_root',
            field='strict_quality.ruff_advisory_budget_by_path_root',
            normalize_name=normalize_rel_path,
        ),
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES': _as_string_tuple(
            strict_quality['ruff_ignored_advisory_rules']
        ),
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE': _as_rel_path(
            strict_quality['ruff_ignored_advisory_output_file'],
            field='strict_quality.ruff_ignored_advisory_output_file',
        ),
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE': _as_rel_path(
            strict_quality['ruff_ignored_advisory_summary_output_file'],
            field='strict_quality.ruff_ignored_advisory_summary_output_file',
        ),
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL': _as_int(
            strict_quality['ruff_ignored_advisory_budget_total'],
            minimum=0,
        ),
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE': _as_named_int_rows(
            strict_quality['ruff_ignored_advisory_budget_by_rule'],
            name_field='rule',
            field='strict_quality.ruff_ignored_advisory_budget_by_rule',
            normalize_name=lambda value: value.strip().upper(),
        ),
        'QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT': _as_named_int_rows(
            strict_quality['ruff_ignored_advisory_budget_by_path_root'],
            name_field='path_root',
            field='strict_quality.ruff_ignored_advisory_budget_by_path_root',
            normalize_name=normalize_rel_path,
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


def _policy_constants(payload: dict) -> dict[str, object]:
    constants: dict[str, object] = {}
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
