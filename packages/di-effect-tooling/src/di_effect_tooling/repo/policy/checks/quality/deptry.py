"""deptry policy helpers.

Responsibility: Load canonical deptry rollout policy from tracked TOML.
Usage: Import constants and helpers in deptry runners and related governance checks.
Boundary: Parse policy file with strict validation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_bool_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

_DEPTRY_POLICY_ENV = 'DI_EFFECT_DEPTRY_POLICY_PATH'
_DEPTRY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/deptry.toml')
_DEPTRY_POLICY_PATH = _DEPTRY_POLICY_DEFAULT_PATH.as_posix()

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'DEPTRY_PACKAGE_ROOT',
    'DEPTRY_SRC_DIR_NAME',
    'DEPTRY_PYPROJECT_FILENAME',
    'DEPTRY_IGNORE_NOTEBOOKS',
    'DEPTRY_ENFORCED_ISSUE_CODES',
    'DEPTRY_IGNORE_ISSUE_CODES',
    'DEPTRY_KNOWN_FIRST_PARTY_MODULES',
    'DEPTRY_GLOBAL_TRIGGER_PATHS',
    'DEPTRY_PACKAGE_MODULE_NAME_MAP',
    '_DEPTRY_PACKAGE_RULE_IGNORES',
)

if TYPE_CHECKING:
    DEPTRY_PACKAGE_ROOT: str
    DEPTRY_SRC_DIR_NAME: str
    DEPTRY_PYPROJECT_FILENAME: str
    DEPTRY_IGNORE_NOTEBOOKS: bool
    DEPTRY_ENFORCED_ISSUE_CODES: Tuple[str, ...]
    DEPTRY_IGNORE_ISSUE_CODES: Tuple[str, ...]
    DEPTRY_KNOWN_FIRST_PARTY_MODULES: Tuple[str, ...]
    DEPTRY_GLOBAL_TRIGGER_PATHS: Tuple[str, ...]
    DEPTRY_PACKAGE_MODULE_NAME_MAP: Dict[str, Tuple[str, ...]]
    _DEPTRY_PACKAGE_RULE_IGNORES: Dict[str, Dict[str, Tuple[str, ...]]]

# ============================================================================
# Public API
# ============================================================================


def deptry_rule_ignores_for_package(package_name: str) -> Dict[str, Tuple[str, ...]]:
    """Return per-rule ignored modules for one package."""
    rule_ignores = cast(
        Dict[str, Dict[str, Tuple[str, ...]]],
        _default_policy_values()['_DEPTRY_PACKAGE_RULE_IGNORES'],
    )
    return dict(rule_ignores.get(package_name, {}))


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_module_name_map(raw: object) -> Dict[str, Tuple[str, ...]]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected scan.package_module_name_map dict, got {type(raw).__name__}')
    parsed: Dict[str, Tuple[str, ...]] = {}
    for raw_package, raw_modules in cast(Dict[str, object], raw).items():
        package = require_string(raw_package, field='scan.package_module_name_map key')
        modules = require_string_tuple(
            raw_modules,
            field=f'scan.package_module_name_map.{package}',
        )
        if not modules:
            raise ValueError(f'scan.package_module_name_map.{package} must be non-empty')
        parsed[package] = modules
    return parsed


def _parse_package_rule_ignores(raw: object) -> Dict[str, Dict[str, Tuple[str, ...]]]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected package_rule_ignore list, got {type(raw).__name__}')
    parsed: Dict[str, Dict[str, Tuple[str, ...]]] = {}
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected package_rule_ignore list[dict], got {type(item).__name__}')
        row = cast(Dict[str, object], item)
        package = require_string(row['package'], field='package_rule_ignore.package')
        rule = require_string(row['rule'], field='package_rule_ignore.rule')
        modules = require_string_tuple(
            row['modules'],
            field='package_rule_ignore.modules',
        )
        if not modules:
            raise ValueError('package_rule_ignore.modules must be non-empty')
        if 'reason' in row:
            require_string(row['reason'], field='package_rule_ignore.reason')
        parsed.setdefault(package, {})[rule] = modules
    return parsed


def _apply_payload(namespace: Dict[str, object], payload: dict) -> None:
    module_globals = namespace
    scan = cast(Dict[str, object], payload['scan'])
    bind_path_fields(
        module_globals,
        scan,
        section='scan',
        bindings=(('DEPTRY_PACKAGE_ROOT', 'package_root'),),
    )
    bind_string_fields(
        module_globals,
        scan,
        section='scan',
        bindings=(
            ('DEPTRY_SRC_DIR_NAME', 'src_dir_name'),
            ('DEPTRY_PYPROJECT_FILENAME', 'pyproject_filename'),
        ),
    )
    bind_bool_fields(
        module_globals,
        scan,
        section='scan',
        bindings=(('DEPTRY_IGNORE_NOTEBOOKS', 'ignore_notebooks'),),
    )
    bind_string_tuple_fields(
        module_globals,
        scan,
        section='scan',
        bindings=(
            ('DEPTRY_ENFORCED_ISSUE_CODES', 'enforced_issue_codes'),
            ('DEPTRY_IGNORE_ISSUE_CODES', 'ignore_issue_codes'),
            ('DEPTRY_KNOWN_FIRST_PARTY_MODULES', 'known_first_party_modules'),
        ),
    )
    bind_path_tuple_fields(
        module_globals,
        scan,
        section='scan',
        bindings=(('DEPTRY_GLOBAL_TRIGGER_PATHS', 'global_trigger_paths'),),
    )
    module_globals['DEPTRY_PACKAGE_MODULE_NAME_MAP'] = _parse_module_name_map(
        scan['package_module_name_map']
    )
    module_globals['_DEPTRY_PACKAGE_RULE_IGNORES'] = _parse_package_rule_ignores(
        payload['package_rule_ignore']
    )


# ============================================================================
# Module State
# ============================================================================

_default_policy_values = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=_DEPTRY_POLICY_ENV,
    default_rel=_DEPTRY_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
