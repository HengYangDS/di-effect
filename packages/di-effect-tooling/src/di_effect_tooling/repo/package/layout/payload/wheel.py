"""Package-data wheel-include checks.

Responsibility: verify wheel include entries cover pkgdata-bearing module roots.
Usage: import from the payload runtime package only.
Boundary: build-manifest include parsing only; package selection and module payload scanning live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Set

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.package.layout.policy import PackageDataLayoutPolicy
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

from .module_scan import _contains_payload_files

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_package_data_wheel_include_issues(
    package: PackageRecord,
    root: Path,
    tracked: Optional[Set[str]],
    *,
    policy: PackageDataLayoutPolicy,
) -> List[str]:
    module_root = package.module_path
    package_data_dir = module_root / policy.pkgdata_dir
    if not _contains_payload_files(package_data_dir, root, tracked, policy=policy):
        return []
    pyproject_path = package.pyproject_path
    if not pyproject_path.is_file():
        return [f'Missing pyproject.toml for package: {package.directory.relative_to(root)}']
    include_entries = _wheel_include_entries(pyproject_path)
    expected = f'/src/{module_root.name}'
    if any(_include_covers_module(entry, expected) for entry in include_entries):
        return []
    return [
        f'Wheel include must cover pkgdata module path: {pyproject_path.relative_to(root).as_posix()} missing "{expected}"'
    ]


def _wheel_include_entries(pyproject_path: Path) -> List[str]:
    try:
        payload = load_toml_mapping(pyproject_path, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return []
    table = mapping_or_empty(payload)
    for key in ('tool', 'hatch', 'build', 'targets', 'wheel'):
        table = mapping_or_empty(table.get(key))
        if not table:
            return []
    include = table.get('include')
    if not isinstance(include, list):
        return []
    return string_sequence(include)


def _include_covers_module(entry: str, expected: str) -> bool:
    text = entry.strip()
    if not text:
        return False
    if text == expected:
        return True
    if text.startswith(expected + '/'):
        return True
    return bool(text.startswith(expected + '*'))
