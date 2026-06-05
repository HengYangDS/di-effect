"""Target collection helpers for scoped policy checks.

Responsibility: Resolve changed-file target sets for scoped policy commands beyond markdown/text.
Usage: Import from policy step builders that need package, Python, import, or registry scope data.
Boundary: Pure target collection only; markdown/text scope helpers live in `text_targets.py`.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.repo.policy.scope.change_flags as policy_change_flags
import di_effect_tooling.repo.python.targets as python_targets
from di_effect_tooling.docs.runtime.paths import is_translation_backup
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_DOCSTRING_TARGET_DIRS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_RUFF_SCOPE
from di_effect_tooling.repo.layout.githooks import GITHOOKS_DIRNAME
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.policy.scope.surfaces.execution_surface_private import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_EXTENSIONLESS_PATHS,
)
from di_effect_tooling.repo.policy.scope.surfaces.execution_surface_private import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_FULL_SCAN_PATHS,
)
from di_effect_tooling.repo.policy.scope.surfaces.execution_surface_private import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS,
)
from di_effect_tooling.repo.policy.scope.surfaces.execution_surface_private import (
    is_execution_surface_private_access_package_entrypoint_path,
)
from di_effect_tooling.repo.policy.scope.surfaces.governance import (
    DOC_REGISTRY_SYNC_FULL_SCAN_PATHS,
)
from di_effect_tooling.repo.policy.scope.surfaces.imports import IMPORT_STYLE_FULL_SCAN_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.imports import (
    MODULE_DEPENDENCY_CONTRACTS_FULL_SCAN_PATHS,
)
from di_effect_tooling.repo.policy.scope.surfaces.imports import (
    PACKAGE_IMPORT_CONTRACTS_FULL_SCAN_PATHS,
)
from di_effect_tooling.repo.policy.scope.surfaces.imports import (
    PUBLIC_IMPORT_CONTRACTS_FULL_SCAN_PATHS,
)
from di_effect_tooling.repo.policy.scope.surfaces.layout import MODULE_LAYOUT_FULL_SCAN_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.layout import MODULE_LAYOUT_FULL_SCAN_PREFIXES
from di_effect_tooling.repo.policy.scope.surfaces.portability import (
    PORTABILITY_IMPORTS_EXTRA_TARGETS,
)
from di_effect_tooling.repo.policy.scope.surfaces.portability import (
    PORTABILITY_IMPORTS_FULL_SCAN_PATHS,
)
from di_effect_tooling.repo.policy.scope.surfaces.resource import RESOURCE_URI_FULL_SCAN_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.resource import RESOURCE_URI_SCAN_SUFFIXES

# ============================================================================
# Types and Constants
# ============================================================================

_PACKAGE_PATH_DEPTH = 2
_PROCESS_LIFECYCLE_TARGET_DIRS = ('packages', 'tools', 'examples', 'tests')
_PUBLIC_IMPORT_CONTRACTS_DOC_PREFIXES = ('docs/', 'examples/', 'packages/')
_PUBLIC_IMPORT_CONTRACTS_PYTHON_PREFIXES = (
    'packages/',
    'tests/',
    'tools/',
    'examples/',
    f'{GITHOOKS_DIRNAME}/',
)

# ============================================================================
# Public API
# ============================================================================


def collect_module_dependency_contract_targets(
    root: Path,
    changed_files: list[str] | None,
) -> list[str]:
    """Return changed package Python targets for module-dependency checks."""
    return _collect_changed_python_targets(
        root,
        changed_files,
        list(PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _matches_target_root(path: str, target: str) -> bool:
    return path == target or path.startswith(target + '/')


def _requires_full_portability_import_scan(changed_files: list[str] | None) -> bool:
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in PORTABILITY_IMPORTS_FULL_SCAN_PATHS)


def _requires_full_resource_uri_scan(changed_files: list[str] | None) -> bool:
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in RESOURCE_URI_FULL_SCAN_PATHS)


def _requires_full_package_import_contracts_scan(changed_files: list[str] | None) -> bool:
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in PACKAGE_IMPORT_CONTRACTS_FULL_SCAN_PATHS)


def _requires_full_public_import_contracts_scan(changed_files: list[str] | None) -> bool:
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in PUBLIC_IMPORT_CONTRACTS_FULL_SCAN_PATHS)


def _requires_full_import_style_scan(changed_files: list[str] | None) -> bool:
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in IMPORT_STYLE_FULL_SCAN_PATHS)


def _requires_full_module_layout_scan(changed_files: list[str] | None) -> bool:
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(
        path in MODULE_LAYOUT_FULL_SCAN_PATHS
        or any(path.startswith(prefix) for prefix in MODULE_LAYOUT_FULL_SCAN_PREFIXES)
        for path in normalized
    )


def _requires_full_execution_surface_private_access_scan(
    changed_files: list[str] | None,
) -> bool:
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in EXECUTION_SURFACE_PRIVATE_ACCESS_FULL_SCAN_PATHS)


def _requires_full_module_dependency_contracts_scan(changed_files: list[str] | None) -> bool:
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in MODULE_DEPENDENCY_CONTRACTS_FULL_SCAN_PATHS)


def _requires_full_doc_registry_sync_scan(changed_files: list[str] | None) -> bool:
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in DOC_REGISTRY_SYNC_FULL_SCAN_PATHS)


def _collect_portability_import_targets(
    root: Path,
    changed_files: list[str] | None,
) -> list[str]:
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    package_sources = {
        src.parent.resolve(): src.relative_to(root).as_posix() for src in package_src_paths(root)
    }
    targets: list[str] = []
    seen = set()
    for path in normalized:
        full_path = (root / Path(path)).resolve()
        if path.startswith('packages/') and path.endswith('pyproject.toml'):
            package_src = package_sources.get(full_path.parent)
            if package_src and package_src not in seen:
                seen.add(package_src)
                targets.append(package_src)
            continue
        if not policy_change_flags._is_python_path(path):
            continue
        if not (
            path.startswith('packages/')
            or any(
                _matches_target_root(path, target) for target in PORTABILITY_IMPORTS_EXTRA_TARGETS
            )
        ):
            continue
        if not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_resource_uri_targets(root: Path, changed_files: list[str] | None) -> list[str]:
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: list[str] = []
    seen = set()
    for path in normalized:
        if not path.lower().endswith(RESOURCE_URI_SCAN_SUFFIXES):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_package_import_contract_targets(
    root: Path,
    changed_files: list[str] | None,
) -> list[str]:
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: list[str] = []
    seen = set()
    for path in normalized:
        parts = Path(path).parts
        if len(parts) < _PACKAGE_PATH_DEPTH or parts[0] != 'packages':
            continue
        package_dir = Path(parts[0]) / parts[1]
        package_dir_text = package_dir.as_posix()
        if path != f'{package_dir_text}/pyproject.toml' and not (
            path.startswith(f'{package_dir_text}/src/') and path.endswith('.py')
        ):
            continue
        full_path = (root / package_dir).resolve()
        if not full_path.is_dir():
            continue
        if package_dir_text in seen:
            continue
        seen.add(package_dir_text)
        targets.append(package_dir_text)
    return targets


def _is_public_import_contract_target(path: str) -> bool:
    if path == 'README.md':
        return True
    if path.lower().endswith('.md') and path.startswith(_PUBLIC_IMPORT_CONTRACTS_DOC_PREFIXES):
        return True
    return policy_change_flags._is_python_path(path) and path.startswith(
        _PUBLIC_IMPORT_CONTRACTS_PYTHON_PREFIXES
    )


def _collect_public_import_contract_targets(changed_files: list[str] | None) -> list[str]:
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: list[str] = []
    seen = set()
    for path in normalized:
        if not _is_public_import_contract_target(path):
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_import_style_targets(
    root: Path,
    changed_files: list[str] | None,
) -> list[str]:
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: list[str] = []
    seen = set()
    for path in normalized:
        if not _is_public_import_contract_target(path):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.exists():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_execution_surface_private_access_targets(
    root: Path,
    changed_files: list[str] | None,
) -> list[str]:
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: list[str] = []
    seen = set()
    for path in normalized:
        if path in seen or not _is_execution_surface_private_access_target(root, path):
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _is_execution_surface_private_access_target(root: Path, path: str) -> bool:
    if path in EXECUTION_SURFACE_PRIVATE_ACCESS_EXTENSIONLESS_PATHS:
        return True
    if is_execution_surface_private_access_package_entrypoint_path(path):
        return True
    if not path.endswith('.py'):
        return False
    if not any(
        _matches_target_root(path, target) for target in EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS
    ):
        return False
    full_path = (root / Path(path)).resolve()
    return not (full_path.exists() and full_path.is_dir())


def _collect_doc_registry_sync_targets(changed_files: list[str] | None) -> list[str]:
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: list[str] = []
    seen = set()
    for path in normalized:
        if not path.startswith('docs/') or not path.lower().endswith('.md'):
            continue
        rel_path = Path(path)
        if is_translation_backup(rel_path):
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _ruff_default_paths() -> list[str]:
    return list(PYTHON_QUALITY_RUFF_SCOPE)


def _collect_ruff_targets(
    root: Path,
    changed_files: list[str] | None,
    flags: dict | None,
) -> list[str]:
    if not changed_files:
        return _ruff_default_paths()
    targets = python_targets.collect_changed_python_targets(
        root,
        policy_change_flags._normalize_changed(changed_files),
        roots=PYTHON_QUALITY_RUFF_SCOPE,
    )
    if targets:
        return targets
    if flags and flags.get('pyproject'):
        return _ruff_default_paths()
    return []


def _collect_pydoclint_targets(root: Path, changed_files: list[str] | None) -> list[str]:
    return _collect_changed_python_targets(
        root, changed_files, list(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )


def _collect_docstr_targets(root: Path, changed_files: list[str] | None) -> list[str]:
    return _collect_changed_python_targets(
        root, changed_files, list(PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS)
    )


def _collect_changed_package_python_targets(
    root: Path, changed_files: list[str] | None
) -> list[str]:
    return _collect_changed_python_targets(
        root,
        changed_files,
        list(PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS),
    )


def _collect_process_lifecycle_targets(root: Path, changed_files: list[str] | None) -> list[str]:
    return _collect_changed_python_targets(
        root,
        changed_files,
        _PROCESS_LIFECYCLE_TARGET_DIRS,
    )


def _collect_changed_python_targets(
    root: Path,
    changed_files: list[str] | None,
    roots: Sequence[str],
) -> list[str]:
    if not changed_files:
        return []
    return python_targets.collect_changed_python_targets(
        root,
        policy_change_flags._normalize_changed(changed_files),
        roots=roots,
    )
