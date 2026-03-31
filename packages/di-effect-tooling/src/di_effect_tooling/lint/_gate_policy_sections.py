"""Private section builders for lint gate policy modules.

Responsibility: map lint gate policy sections into exported constant payloads.
Usage: imported by sibling lint gate policy modules only.
Boundary: translate validated policy payloads into flat constant mappings.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_tooling.lint._gate_policy_parsing import _as_bool
from di_effect_tooling.lint._gate_policy_parsing import _as_extensions
from di_effect_tooling.lint._gate_policy_parsing import _as_int
from di_effect_tooling.lint._gate_policy_parsing import _as_modes
from di_effect_tooling.lint._gate_policy_parsing import _as_rel_path
from di_effect_tooling.lint._gate_policy_parsing import _as_string_tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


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
        'DOC_CHECKS_LOCAL_ANCHORS_ENABLED': _as_bool(doc_checks['local_anchors_enabled']),
        'DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY': _as_bool(doc_checks['local_anchors_file_only']),
        'DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS': _as_bool(
            doc_checks['local_anchors_include_fragments']
        ),
        'DOC_MODULES_DEFAULT_PATHS': _as_string_tuple(
            doc_modules['default_paths'],
            normalize_paths=True,
        ),
        'DOC_MODULES_LOCAL_PREFIXES': _as_string_tuple(doc_modules['local_prefixes']),
        'DOC_MODULES_PLACEHOLDER_MARKERS': _as_string_tuple(doc_modules['placeholder_markers']),
        'DOC_MODULES_PLACEHOLDER_TOKENS': _as_string_tuple(doc_modules['placeholder_tokens']),
        'DOC_MODULES_TOKEN_WRAPPERS': raw_wrappers.strip(),
        'VALE_DEFAULT_PATHS': _as_string_tuple(
            vale['default_paths'],
            normalize_paths=True,
        ),
        'VALE_DOC_EXTENSIONS': _as_extensions(vale['doc_extensions']),
        'VALE_EXCLUDE_PREFIXES': _as_string_tuple(vale['exclude_prefixes']),
        'VALE_INCLUDE_SSOT_DEFAULT': _as_bool(vale['include_ssot_default']),
        'VALE_BATCH_SIZE': _as_int(vale['batch_size']),
        'DOC_LINKS_DEFAULT_ROOT': _as_rel_path(
            doc_links['default_root'],
            field='doc_links.default_root',
        ),
    }


def _python_policy_constants(payload: dict) -> Dict[str, object]:
    python_quality = payload['python_quality']
    return {
        'PYTHON_QUALITY_RUFF_SCOPE': _as_string_tuple(
            python_quality['ruff_scope'],
            normalize_paths=True,
        ),
        'PYTHON_QUALITY_DOCSTRING_TARGET_DIRS': _as_string_tuple(
            python_quality['docstring_target_dirs'],
            normalize_paths=True,
        ),
        'PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS': _as_string_tuple(
            python_quality['changed_package_roots'],
            normalize_paths=True,
        ),
        'PYTHON_QUALITY_PY36_EXTRA_ROOTS': _as_string_tuple(
            python_quality['py36_extra_roots'],
            normalize_paths=True,
        ),
    }


def _quality_policy_constants(payload: dict) -> Dict[str, object]:
    policy_gates = payload['policy_gates']
    quality_inventory = payload['quality_inventory']
    strict_quality = payload['strict_quality']
    advisory_quality = payload['advisory_quality']

    strict_modes = _as_modes(strict_quality['modes'])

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
        'QUALITY_STRICT_AUDIT_MODES': strict_modes,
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
