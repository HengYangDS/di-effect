"""Target collection helpers for scoped policy checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

import di_effect_tooling.repo.policy.change_flags as policy_change_flags
from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.docs.paths import is_translation_backup
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_DOCSTRING_TARGET_DIRS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_PY36_EXTRA_ROOTS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_RUFF_SCOPE
from di_effect_tooling.repo.assembly_dependency_contracts_policy import (
    ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_PATH,
)
from di_effect_tooling.repo.compat_capability_authority_policy import (
    COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH,
)
from di_effect_tooling.repo.module_dependency_contracts_policy import (
    MODULE_DEPENDENCY_CONTRACTS_POLICY_PATH,
)
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.policy.constants import MAX_INLINE_TARGETS
from di_effect_tooling.repo.policy.constants import MAX_INLINE_TARGETS_LEN
from di_effect_tooling.repo.policy.constants import POLICY_CHANGES_MD_ENV
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_EXTRA_ROOTS
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_POLICY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_RULES_POLICY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_URI_REGISTRY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_URI_SCAN_SUFFIXES
from di_effect_tooling.repo.script_private_access_policy import SCRIPT_PRIVATE_ACCESS_POLICY_PATH
from di_effect_tooling.repo.script_private_access_policy import SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS

# Changed-only scope for compat/resource checks
_COMPAT_IMPORTS_EXTRA_TARGETS = tuple(Path(item).as_posix() for item in PY36_COMPAT_EXTRA_ROOTS)
_COMPAT_IMPORTS_FULL_SCAN_PATHS = {
    COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH,
    PY36_COMPAT_POLICY_PATH,
    'packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/py36_compat_policy.py',
    'scripts/checks/check_compat_imports.py',
}
_RESOURCE_URI_FULL_SCAN_PATHS = {
    RESOURCE_RULES_POLICY_PATH,
    RESOURCE_URI_REGISTRY_PATH.as_posix(),
    'packages/di-effect-tooling/src/di_effect_tooling/repo/resource_rules_policy.py',
}
_PACKAGE_IMPORT_CONTRACTS_FULL_SCAN_PATHS = {
    ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_PATH,
    'packages/di-effect-tooling/src/di_effect_tooling/repo/assembly_dependency_contracts_policy.py',
}
_SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS = tuple(
    Path(item).as_posix() for item in SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS
)
_SCRIPT_PRIVATE_ACCESS_FULL_SCAN_PATHS = {
    SCRIPT_PRIVATE_ACCESS_POLICY_PATH,
    'packages/di-effect-tooling/src/di_effect_tooling/repo/script_private_access_policy.py',
}
_MODULE_DEPENDENCY_CONTRACTS_FULL_SCAN_PATHS = {
    MODULE_DEPENDENCY_CONTRACTS_POLICY_PATH,
    'packages/di-effect-tooling/src/di_effect_tooling/repo/module_dependency_contracts_policy.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/module_scope_analysis.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/import_surface_analysis.py',
    'scripts/checks/check_module_dependency_contracts.py',
}
_DOC_REGISTRY_SYNC_FULL_SCAN_PATHS = {
    'docs/_meta/registry.toml',
    'docs/_meta/taxonomy.toml',
    'docs/_meta/redirects.toml',
    'packages/di-effect-tooling/src/di_effect_tooling/docs/control_plane.py',
    'packages/di-effect-tooling/src/di_effect_tooling/docs/mdformat.py',
    'packages/di-effect-tooling/src/di_effect_tooling/docs/paths.py',
    'scripts/docs/generate_ssot_views.py',
}
_RESOURCE_URI_SCAN_SUFFIXES = tuple(str(item).lower() for item in RESOURCE_URI_SCAN_SUFFIXES)
_PROCESS_LIFECYCLE_TARGET_DIRS = ('packages', 'scripts', 'tools', 'examples', 'tests')
_GUIDELINES_LINK_SKIP_PREFIXES = (
    'docs/',
    'var/',
    '.git/',
    '.idea/',
    'tools/',
    'venvs/',
    '.venv/',
    'venv/',
    'build/',
    'dist/',
    '.build/',
)


def _matches_target_root(path: str, target: str) -> bool:
    """Return whether one path belongs to a scoped target root.

    Args:
        path (str): Path to check.
        target (str): Scoped target root name.

    Returns:
        bool: True if path belongs to the target root.
    """
    return path == target or path.startswith(target + '/')


def _requires_full_compat_import_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether compat-import changes require a full-repo scan.

    Args:
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        bool: True if full scan is required.
    """
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in _COMPAT_IMPORTS_FULL_SCAN_PATHS)


def _requires_full_resource_uri_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether resource-URI changes require a full-repo scan.

    Args:
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        bool: True if full scan is required.
    """
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in _RESOURCE_URI_FULL_SCAN_PATHS)


def _requires_full_package_import_contracts_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether package-import contract changes require a full-repo scan.

    Args:
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        bool: True if full scan is required.
    """
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in _PACKAGE_IMPORT_CONTRACTS_FULL_SCAN_PATHS)


def _requires_full_script_private_access_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether script-private-access changes require a full-repo scan.

    Args:
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        bool: True if full scan is required.
    """
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in _SCRIPT_PRIVATE_ACCESS_FULL_SCAN_PATHS)


def _requires_full_module_dependency_contracts_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether module-dependency contract changes require a full-repo scan.

    Args:
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        bool: True if full scan is required.
    """
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in _MODULE_DEPENDENCY_CONTRACTS_FULL_SCAN_PATHS)


def _requires_full_doc_registry_sync_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether doc-registry changes require a full-repo scan.

    Args:
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        bool: True if full scan is required.
    """
    if not changed_files:
        return False
    normalized = set(policy_change_flags._normalize_changed(changed_files))
    return any(path in normalized for path in _DOC_REGISTRY_SYNC_FULL_SCAN_PATHS)


def _collect_compat_import_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed-only compat-import targets.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of compat-import targets.
    """
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    package_sources = {
        src.parent.resolve(): src.relative_to(root).as_posix() for src in package_src_paths(root)
    }
    targets: List[str] = []
    seen = set()
    for path in normalized:
        full_path = (root / Path(path)).resolve()
        if path.startswith('packages/') and path.endswith('pyproject.toml'):
            package_src = package_sources.get(full_path.parent)
            if package_src and package_src not in seen:
                seen.add(package_src)
                targets.append(package_src)
            continue
        if not path.endswith('.py'):
            continue
        if not (
            path.startswith('packages/')
            or any(_matches_target_root(path, target) for target in _COMPAT_IMPORTS_EXTRA_TARGETS)
        ):
            continue
        if not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_resource_uri_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed-only resource-URI scan targets.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of resource-URI targets.
    """
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not path.lower().endswith(_RESOURCE_URI_SCAN_SUFFIXES):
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
    changed_files: Optional[List[str]],
) -> List[str]:
    """Return changed package dirs relevant to package-import contracts.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of package directory targets.
    """
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        parts = Path(path).parts
        if len(parts) < 2 or parts[0] != 'packages':
            continue
        package_dir = Path(parts[0]) / parts[1]
        package_dir_text = package_dir.as_posix()
        if path == '{0}/pyproject.toml'.format(package_dir_text):
            pass
        elif not (path.startswith('{0}/src/'.format(package_dir_text)) and path.endswith('.py')):
            continue
        full_path = (root / package_dir).resolve()
        if not full_path.is_dir():
            continue
        if package_dir_text in seen:
            continue
        seen.add(package_dir_text)
        targets.append(package_dir_text)
    return targets


def _collect_script_private_access_targets(
    root: Path,
    changed_files: Optional[List[str]],
) -> List[str]:
    """Return changed script Python targets for script private-access checks.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of script private-access targets.
    """
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not path.endswith('.py'):
            continue
        if not any(
            _matches_target_root(path, target) for target in _SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS
        ):
            continue
        full_path = (root / Path(path)).resolve()
        if full_path.exists() and full_path.is_dir():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_doc_registry_sync_targets(changed_files: Optional[List[str]]) -> List[str]:
    """Return changed docs markdown targets for scoped doc-registry sync.

    Args:
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of doc-registry sync targets.
    """
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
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


# ============================================================================
# Helpers
# ============================================================================


def _ruff_default_paths() -> List[str]:
    """Return default ruff scan roots.

    Returns:
        List[str]: Default ruff scan roots.
    """
    return list(PYTHON_QUALITY_RUFF_SCOPE)


def _collect_ruff_targets(
    root: Path,
    changed_files: Optional[List[str]],
    flags: Optional[dict],
) -> List[str]:
    """Collect ruff targets for changed-only mode.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.
        flags (Optional[dict]): Action flags.

    Returns:
        List[str]: List of ruff targets.
    """
    if not changed_files:
        return _ruff_default_paths()
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
    for path in normalized:
        if not path.endswith(('.py', '.pyi')):
            continue
        full_path = (root / Path(path)).resolve()
        if full_path.is_file():
            targets.append(path)
    if targets:
        return targets
    if flags and flags.get('pyproject'):
        return _ruff_default_paths()
    return []


def _collect_pydoclint_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files for pydoclint.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of pydoclint targets.
    """
    return _collect_changed_python_targets(
        root, changed_files, list(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )


def _collect_docstr_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files for docstring coverage.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of docstring coverage targets.
    """
    return _collect_changed_python_targets(
        root, changed_files, list(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )


def _path_under_roots(path: Path, roots: List[Path]) -> bool:
    """Return whether path belongs to any root.

    Args:
        path (Path): Path to check.
        roots (List[Path]): List of root paths.

    Returns:
        bool: True if path is under any of the roots.
    """
    for root in roots:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def _py36_allowed_roots(root: Path) -> List[Path]:
    """Resolve roots covered by py36 compatibility checks.

    Args:
        root (Path): Repository root.

    Returns:
        List[Path]: List of allowed root paths.
    """
    roots = [path.resolve() for path in package_src_paths(root)]
    for extra in PYTHON_QUALITY_PY36_EXTRA_ROOTS:
        path = (root / extra).resolve()
        if path.exists():
            roots.append(path)
    return roots


def _collect_py36_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files eligible for py36 check.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of py36 targets.
    """
    if not changed_files:
        return []
    allowed_roots = _py36_allowed_roots(root)
    if not allowed_roots:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not path.endswith('.py'):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if not _path_under_roots(full_path, allowed_roots):
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_changed_package_python_targets(
    root: Path, changed_files: Optional[List[str]]
) -> List[str]:
    """Return changed package Python targets.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of package Python targets.
    """
    return _collect_changed_python_targets(
        root,
        changed_files,
        list(PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS),
    )


def _collect_process_lifecycle_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python targets relevant to lifecycle audits.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of lifecycle targets.
    """
    return _collect_changed_python_targets(
        root,
        changed_files,
        _PROCESS_LIFECYCLE_TARGET_DIRS,
    )


def _collect_module_dependency_contract_targets(
    root: Path,
    changed_files: Optional[List[str]],
) -> List[str]:
    """Return changed package Python targets for module-dependency checks.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of dependency targets.
    """
    return _collect_changed_package_python_targets(root, changed_files)


def _collect_changed_python_targets(
    root: Path,
    changed_files: Optional[List[str]],
    roots: Sequence[str],
) -> List[str]:
    """Return changed Python targets under provided roots.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.
        roots (Sequence[str]): List of root names.

    Returns:
        List[str]: List of changed Python targets.
    """
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    prefixes = tuple(f'{root_name}/' for root_name in roots)
    for path in normalized:
        if not path.endswith(('.py', '.pyi')):
            continue
        if not path.startswith(prefixes):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_markdown_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Markdown targets.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of Markdown targets.
    """
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not path.lower().endswith('.md'):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_guidelines_link_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed markdown files relevant to the guidelines-link audit.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of guidelines link check targets.
    """
    markdown_targets = _collect_markdown_targets(root, changed_files)
    return [
        path for path in markdown_targets if not path.startswith(_GUIDELINES_LINK_SKIP_PREFIXES)
    ]


def _include_changes_md(policy_mode: str) -> bool:
    """Return whether policy includes markdown within OpenSpec change folders.

    Args:
        policy_mode (str): Active policy mode.

    Returns:
        bool: True if changes should be included.
    """
    return get_env_bool(
        POLICY_CHANGES_MD_ENV,
        default=policy_mode in ('full', 'scheduled'),
    )


def _filter_markdown_targets(markdown_targets: List[str], *, include_changes: bool) -> List[str]:
    """Filter markdown targets according to include-changes policy.

    Args:
        markdown_targets (List[str]): Input Markdown targets.
        include_changes (bool): Whether to include OpenSpec changes.

    Returns:
        List[str]: Filtered Markdown targets.
    """
    if include_changes:
        return markdown_targets
    return [path for path in markdown_targets if not path.startswith('openspec/changes/')]


def _collect_bom_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return text files for BOM checks.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of BOM check targets.
    """
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not policy_change_flags._is_text_path(path):
            continue
        try:
            full_path = (root / Path(path)).resolve()
        except OSError:
            full_path = root / Path(path)
        if not full_path.exists() or not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _should_inline_targets(targets: List[str]) -> bool:
    """Return whether provided targets should be passed inline in CLI command.

    Args:
        targets (List[str]): List of targets.

    Returns:
        bool: True if targets should be inlined.
    """
    if not targets:
        return True
    total_len = sum(len(path) for path in targets) + len(targets) * 2
    return not (len(targets) > MAX_INLINE_TARGETS or total_len > MAX_INLINE_TARGETS_LEN)
