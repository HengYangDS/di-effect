"""Package layout policy helpers.

Responsibility: load tracked package layout policy used by root and payload layout checks.
Usage: import from package layout runtime helpers that need canonical layout policy.
Boundary: policy loading and validation only; repository walking and issue collection live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import load_parsed_toml_policy
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_DATA_LAYOUT_POLICY_ENV = 'DI_EFFECT_PACKAGE_DATA_LAYOUT_POLICY_PATH'
PACKAGE_DATA_LAYOUT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/package_data_layout.toml')
PACKAGE_DATA_LAYOUT_POLICY_PATH = PACKAGE_DATA_LAYOUT_POLICY_DEFAULT_PATH.as_posix()
_LAYOUT_PATH_BINDINGS = (('packages_root', 'packages_root'),)
_LAYOUT_STRING_BINDINGS = (
    ('pkgdata_dir', 'pkgdata_dir'),
    ('package_typed_marker', 'package_typed_marker'),
)
_LAYOUT_TUPLE_BINDINGS = (
    ('disallowed_storage_dirs', 'disallowed_storage_dirs'),
    ('python_module_suffixes', 'python_module_suffixes'),
    ('ignored_dir_names', 'ignored_dir_names'),
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class PackageDataLayoutPolicy:
    """Loaded package data-layout policy."""

    packages_root: str
    pkgdata_dir: str
    disallowed_storage_dirs: Tuple[str, ...]
    forbidden_dir_names: Tuple[str, ...]
    python_module_suffixes: Tuple[str, ...]
    package_typed_marker: str
    ignored_dir_names: Tuple[str, ...]
    forbidden_root_files: Tuple[str, ...]
    forbidden_root_file_stems: Tuple[str, ...]


def load_package_data_layout_policy(root: Optional[Path] = None) -> PackageDataLayoutPolicy:
    """Return the parsed package data-layout policy."""
    return load_parsed_toml_policy(
        root=root,
        env_key=PACKAGE_DATA_LAYOUT_POLICY_ENV,
        default_rel=PACKAGE_DATA_LAYOUT_POLICY_DEFAULT_PATH,
        parse_policy=_parse_package_data_layout_policy,
        error_label='package data-layout policy',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_package_data_layout_policy(payload: dict) -> PackageDataLayoutPolicy:
    values: Dict[str, object] = {}
    layout = payload['layout']
    bind_path_fields(
        values,
        layout,
        section='layout',
        bindings=_LAYOUT_PATH_BINDINGS,
    )
    bind_string_fields(
        values,
        layout,
        section='layout',
        bindings=_LAYOUT_STRING_BINDINGS,
    )
    bind_string_tuple_fields(
        values,
        layout,
        section='layout',
        bindings=_LAYOUT_TUPLE_BINDINGS,
    )
    values['forbidden_root_files'] = require_string_tuple(
        layout.get('forbidden_root_files', []),
        field='layout.forbidden_root_files',
    )
    values['forbidden_dir_names'] = require_string_tuple(
        layout.get('forbidden_dir_names', []),
        field='layout.forbidden_dir_names',
    )
    values['forbidden_root_file_stems'] = require_string_tuple(
        layout.get('forbidden_root_file_stems', []),
        field='layout.forbidden_root_file_stems',
    )
    return PackageDataLayoutPolicy(
        packages_root=cast(str, values['packages_root']),
        pkgdata_dir=cast(str, values['pkgdata_dir']),
        disallowed_storage_dirs=cast(Tuple[str, ...], values['disallowed_storage_dirs']),
        forbidden_dir_names=values['forbidden_dir_names'],
        python_module_suffixes=cast(Tuple[str, ...], values['python_module_suffixes']),
        package_typed_marker=cast(str, values['package_typed_marker']),
        ignored_dir_names=cast(Tuple[str, ...], values['ignored_dir_names']),
        forbidden_root_files=values['forbidden_root_files'],
        forbidden_root_file_stems=values['forbidden_root_file_stems'],
    )
