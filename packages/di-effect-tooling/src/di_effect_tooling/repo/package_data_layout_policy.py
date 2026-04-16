"""Package data layout policy helpers.

Responsibility: Load package data naming/layout rules from policy TOML.
Usage: Import constants in package data layout checks.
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
    'PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS',
    'PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES',
    'PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER',
    'PACKAGE_DATA_LAYOUT_PACKAGES_ROOT',
    'PACKAGE_DATA_LAYOUT_PKGDATA_DIR',
    'PACKAGE_DATA_LAYOUT_POLICY_DEFAULT_PATH',
    'PACKAGE_DATA_LAYOUT_POLICY_ENV',
    'PACKAGE_DATA_LAYOUT_POLICY_PATH',
    'PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES',
]

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_DATA_LAYOUT_POLICY_ENV = 'DI_EFFECT_PACKAGE_DATA_LAYOUT_POLICY_PATH'
PACKAGE_DATA_LAYOUT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/package_data_layout.toml')
PACKAGE_DATA_LAYOUT_POLICY_PATH = PACKAGE_DATA_LAYOUT_POLICY_DEFAULT_PATH.as_posix()

PACKAGE_DATA_LAYOUT_PACKAGES_ROOT = None  # type: object
PACKAGE_DATA_LAYOUT_PKGDATA_DIR = None  # type: object
PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS = None  # type: object
PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES = None  # type: object
PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER = None  # type: object
PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _apply_payload(payload: dict) -> None:
    global PACKAGE_DATA_LAYOUT_PACKAGES_ROOT  # noqa: PLW0603
    global PACKAGE_DATA_LAYOUT_PKGDATA_DIR  # noqa: PLW0603
    global PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS  # noqa: PLW0603
    global PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES  # noqa: PLW0603
    global PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER  # noqa: PLW0603
    global PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES  # noqa: PLW0603

    layout = payload['layout']

    raw_packages_root = layout['packages_root']
    if not isinstance(raw_packages_root, str):
        raise TypeError(f'Expected packages_root str, got {type(raw_packages_root).__name__}')
    PACKAGE_DATA_LAYOUT_PACKAGES_ROOT = normalize_rel_path(raw_packages_root)

    raw_pkgdata = layout['pkgdata_dir']
    if not isinstance(raw_pkgdata, str):
        raise TypeError(f'Expected pkgdata_dir str, got {type(raw_pkgdata).__name__}')
    PACKAGE_DATA_LAYOUT_PKGDATA_DIR = raw_pkgdata.strip()

    PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS = _as_string_tuple(
        layout['disallowed_storage_dirs']
    )
    PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES = _as_string_tuple(layout['python_module_suffixes'])

    raw_typed = layout['package_typed_marker']
    if not isinstance(raw_typed, str):
        raise TypeError(f'Expected package_typed_marker str, got {type(raw_typed).__name__}')
    PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER = raw_typed.strip()

    PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES = _as_string_tuple(layout['ignored_dir_names'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PACKAGE_DATA_LAYOUT_POLICY_ENV,
    default_rel=PACKAGE_DATA_LAYOUT_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
