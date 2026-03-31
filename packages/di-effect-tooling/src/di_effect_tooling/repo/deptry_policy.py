"""deptry policy helpers.

Responsibility: Load canonical deptry rollout policy from tracked TOML.
Usage: Import constants and helpers in deptry runners and related governance checks.
Boundary: Parse policy file with strict validation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEPTRY_ENFORCED_ISSUE_CODES',
    'DEPTRY_GLOBAL_TRIGGER_PATHS',
    'DEPTRY_IGNORE_ISSUE_CODES',
    'DEPTRY_IGNORE_NOTEBOOKS',
    'DEPTRY_PACKAGE_MODULE_NAME_MAP',
    'DEPTRY_PACKAGE_ROOT',
    'DEPTRY_POLICY_DEFAULT_PATH',
    'DEPTRY_POLICY_ENV',
    'DEPTRY_PYPROJECT_FILENAME',
    'DEPTRY_SRC_DIR_NAME',
    'deptry_rule_ignores_for_package',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEPTRY_POLICY_ENV = 'DI_EFFECT_DEPTRY_POLICY_PATH'
DEPTRY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/deptry.toml')
DEPTRY_POLICY_PATH = DEPTRY_POLICY_DEFAULT_PATH.as_posix()


def deptry_rule_ignores_for_package(package_name: str) -> Dict[str, Tuple[str, ...]]:
    """Return per-rule ignored modules for one package."""
    return dict(DEPTRY_PACKAGE_RULE_IGNORES.get(package_name, {}))


def _as_string(raw: object, *, field: str, normalize_paths: bool = False) -> str:
    """Validate and normalize one string field."""
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    token = normalize_rel_path(raw) if normalize_paths else raw.strip()
    if not token:
        raise ValueError(f'{field} must be non-empty')
    return token


def _as_bool(raw: object, *, field: str) -> bool:
    """Validate one boolean field."""
    if not isinstance(raw, bool):
        raise TypeError(f'Expected {field} bool, got {type(raw).__name__}')
    return raw


def _as_string_tuple(
    raw: object,
    *,
    field: str,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert one raw list payload into a normalized string tuple."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {field} list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _parse_module_name_map(raw: object) -> Dict[str, Tuple[str, ...]]:
    """Parse package-to-module mapping rows."""
    if not isinstance(raw, dict):
        raise TypeError(f'Expected scan.package_module_name_map dict, got {type(raw).__name__}')
    parsed: Dict[str, Tuple[str, ...]] = {}
    for raw_package, raw_modules in cast(Dict[str, object], raw).items():
        package = _as_string(raw_package, field='scan.package_module_name_map key')
        modules = _as_string_tuple(
            raw_modules,
            field=f'scan.package_module_name_map.{package}',
        )
        if not modules:
            raise ValueError(f'scan.package_module_name_map.{package} must be non-empty')
        parsed[package] = modules
    return parsed


def _parse_package_rule_ignores(raw: object) -> Dict[str, Dict[str, Tuple[str, ...]]]:
    """Parse per-package deptry rule ignores."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected package_rule_ignore list, got {type(raw).__name__}')
    parsed: Dict[str, Dict[str, Tuple[str, ...]]] = {}
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected package_rule_ignore list[dict], got {type(item).__name__}')
        row = cast(Dict[str, object], item)
        package = _as_string(row['package'], field='package_rule_ignore.package')
        rule = _as_string(row['rule'], field='package_rule_ignore.rule')
        modules = _as_string_tuple(
            row['modules'],
            field='package_rule_ignore.modules',
        )
        if not modules:
            raise ValueError('package_rule_ignore.modules must be non-empty')
        if 'reason' in row:
            _as_string(row['reason'], field='package_rule_ignore.reason')
        parsed.setdefault(package, {})[rule] = modules
    return parsed


def _apply_payload(payload: dict) -> None:
    """Apply one loaded policy payload to module globals."""
    global DEPTRY_PACKAGE_ROOT  # noqa: PLW0603
    global DEPTRY_SRC_DIR_NAME  # noqa: PLW0603
    global DEPTRY_PYPROJECT_FILENAME  # noqa: PLW0603
    global DEPTRY_IGNORE_NOTEBOOKS  # noqa: PLW0603
    global DEPTRY_ENFORCED_ISSUE_CODES  # noqa: PLW0603
    global DEPTRY_IGNORE_ISSUE_CODES  # noqa: PLW0603
    global DEPTRY_GLOBAL_TRIGGER_PATHS  # noqa: PLW0603
    global DEPTRY_PACKAGE_MODULE_NAME_MAP  # noqa: PLW0603
    global DEPTRY_PACKAGE_RULE_IGNORES  # noqa: PLW0603

    scan = payload['scan']
    DEPTRY_PACKAGE_ROOT = _as_string(
        scan['package_root'], field='scan.package_root', normalize_paths=True
    )
    DEPTRY_SRC_DIR_NAME = _as_string(scan['src_dir_name'], field='scan.src_dir_name')
    DEPTRY_PYPROJECT_FILENAME = _as_string(
        scan['pyproject_filename'],
        field='scan.pyproject_filename',
    )
    DEPTRY_IGNORE_NOTEBOOKS = _as_bool(scan['ignore_notebooks'], field='scan.ignore_notebooks')
    DEPTRY_ENFORCED_ISSUE_CODES = _as_string_tuple(
        scan['enforced_issue_codes'],
        field='scan.enforced_issue_codes',
    )
    DEPTRY_IGNORE_ISSUE_CODES = _as_string_tuple(
        scan['ignore_issue_codes'],
        field='scan.ignore_issue_codes',
    )
    DEPTRY_GLOBAL_TRIGGER_PATHS = _as_string_tuple(
        scan['global_trigger_paths'],
        field='scan.global_trigger_paths',
        normalize_paths=True,
    )
    DEPTRY_PACKAGE_MODULE_NAME_MAP = _parse_module_name_map(scan['package_module_name_map'])
    DEPTRY_PACKAGE_RULE_IGNORES = _parse_package_rule_ignores(payload['package_rule_ignore'])


_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DEPTRY_POLICY_ENV,
    default_rel=DEPTRY_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
