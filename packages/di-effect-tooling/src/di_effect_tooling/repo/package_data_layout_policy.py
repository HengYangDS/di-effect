"""Package data layout policy helpers.

Responsibility: Load package data naming/layout rules from policy TOML.
Usage: Import constants in package data layout checks.
Boundary: Parse policy file with safe fallbacks.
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

_DEFAULT_PACKAGES_ROOT = ''
_DEFAULT_PKGDATA_DIR = ''
_DEFAULT_DISALLOWED_STORAGE_DIRS = ()
_DEFAULT_PY_MODULE_SUFFIXES = ()
_DEFAULT_PACKAGE_TYPED_MARKER = ''
_DEFAULT_IGNORED_DIR_NAMES = ()

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object,
    *,
    fallback: Sequence[str],
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        fallback (Sequence[str]): Fallback tuple source.
        normalize_paths (bool): Normalize entries as relative paths when True.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global PACKAGE_DATA_LAYOUT_PACKAGES_ROOT  # noqa: PLW0603
    global PACKAGE_DATA_LAYOUT_PKGDATA_DIR  # noqa: PLW0603
    global PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS  # noqa: PLW0603
    global PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES  # noqa: PLW0603
    global PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER  # noqa: PLW0603
    global PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES  # noqa: PLW0603

    layout = payload.get('layout')
    if not isinstance(layout, dict):
        return
    raw_packages_root = layout.get('packages_root')
    if isinstance(raw_packages_root, str):
        token = normalize_rel_path(raw_packages_root)
        if token:
            PACKAGE_DATA_LAYOUT_PACKAGES_ROOT = token
    raw_pkgdata = layout.get('pkgdata_dir')
    if isinstance(raw_pkgdata, str) and raw_pkgdata.strip():
        PACKAGE_DATA_LAYOUT_PKGDATA_DIR = raw_pkgdata.strip()
    PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS = _as_string_tuple(
        layout.get('disallowed_storage_dirs'),
        fallback=_DEFAULT_DISALLOWED_STORAGE_DIRS,
    )
    PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES = _as_string_tuple(
        layout.get('python_module_suffixes'),
        fallback=_DEFAULT_PY_MODULE_SUFFIXES,
    )
    raw_typed = layout.get('package_typed_marker')
    if isinstance(raw_typed, str) and raw_typed.strip():
        PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER = raw_typed.strip()
    PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES = _as_string_tuple(
        layout.get('ignored_dir_names'),
        fallback=_DEFAULT_IGNORED_DIR_NAMES,
    )


# ============================================================================
# Module State
# ============================================================================

PACKAGE_DATA_LAYOUT_PACKAGES_ROOT = _DEFAULT_PACKAGES_ROOT
PACKAGE_DATA_LAYOUT_PKGDATA_DIR = _DEFAULT_PKGDATA_DIR
PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS = tuple(_DEFAULT_DISALLOWED_STORAGE_DIRS)
PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES = tuple(_DEFAULT_PY_MODULE_SUFFIXES)
PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER = _DEFAULT_PACKAGE_TYPED_MARKER
PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES = tuple(_DEFAULT_IGNORED_DIR_NAMES)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=PACKAGE_DATA_LAYOUT_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_PACKAGES_ROOT = PACKAGE_DATA_LAYOUT_PACKAGES_ROOT
_DEFAULT_PKGDATA_DIR = PACKAGE_DATA_LAYOUT_PKGDATA_DIR
_DEFAULT_DISALLOWED_STORAGE_DIRS = PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS
_DEFAULT_PY_MODULE_SUFFIXES = PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES
_DEFAULT_PACKAGE_TYPED_MARKER = PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER
_DEFAULT_IGNORED_DIR_NAMES = PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=PACKAGE_DATA_LAYOUT_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
