"""Target collection helpers for scoped policy checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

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
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_EXTRA_ROOTS
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_POLICY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_RULES_POLICY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_URI_REGISTRY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_URI_SCAN_SUFFIXES
from di_effect_tooling.repo.script_private_access_policy import SCRIPT_PRIVATE_ACCESS_POLICY_PATH
from di_effect_tooling.repo.script_private_access_policy import SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS
from scripts.run.policy import change_flags as policy_change_flags
from scripts.run.policy.constants import MAX_INLINE_TARGETS
from scripts.run.policy.constants import MAX_INLINE_TARGETS_LEN
from scripts.run.policy.constants import POLICY_CHANGES_MD_ENV

# ============================================================================
# Types and Constants
# ============================================================================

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
    """Return whether one path belongs to a scoped target root."""
    return path == target or path.startswith(target + '/')


def _requires_full_compat_import_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether compat-import changes require a full-repo scan."""
    if not changed_files:
        return False
    normalized = set(policy_change_flags.normalize_changed(changed_files))
    return any(path in normalized for path in _COMPAT_IMPORTS_FULL_SCAN_PATHS)


def _requires_full_resource_uri_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether resource-URI changes require a full-repo scan."""
    if not changed_files:
        return False
    normalized = set(policy_change_flags.normalize_changed(changed_files))
    return any(path in normalized for path in _RESOURCE_URI_FULL_SCAN_PATHS)


def _requires_full_package_import_contracts_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether package-import contract changes require a full-repo scan."""
    if not changed_files:
        return False
    normalized = set(policy_change_flags.normalize_changed(changed_files))
    return any(path in normalized for path in _PACKAGE_IMPORT_CONTRACTS_FULL_SCAN_PATHS)


def _requires_full_script_private_access_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether script private-access changes require a full-repo scan."""
    if not changed_files:
        return False
    normalized = set(policy_change_flags.normalize_changed(changed_files))
    return any(path in normalized for path in _SCRIPT_PRIVATE_ACCESS_FULL_SCAN_PATHS)


def _requires_full_module_dependency_contracts_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether module-dependency changes require a full-repo scan."""
    if not changed_files:
        return False
    normalized = set(policy_change_flags.normalize_changed(changed_files))
    return any(path in normalized for path in _MODULE_DEPENDENCY_CONTRACTS_FULL_SCAN_PATHS)


def _requires_full_doc_registry_sync_scan(changed_files: Optional[List[str]]) -> bool:
    """Return whether doc-registry sync changes require a full-repo scan."""
    if not changed_files:
        return False
    normalized = set(policy_change_flags.normalize_changed(changed_files))
    return any(path in normalized for path in _DOC_REGISTRY_SYNC_FULL_SCAN_PATHS)


def _collect_compat_import_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed-only compat-import targets."""
    if not changed_files:
        return []
    normalized = policy_change_flags.normalize_changed(changed_files)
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
    """Return changed-only resource-URI scan targets."""
    if not changed_files:
        return []
    normalized = policy_change_flags.normalize_changed(changed_files)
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
    """Return changed package dirs relevant to package-import contracts."""
    if not changed_files:
        return []
    normalized = policy_change_flags.normalize_changed(changed_files)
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
    """Return changed script Python targets for script private-access checks."""
    if not changed_files:
        return []
    normalized = policy_change_flags.normalize_changed(changed_files)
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
    """Return changed docs markdown targets for scoped doc-registry sync."""
    if not changed_files:
        return []
    normalized = policy_change_flags.normalize_changed(changed_files)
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
    """Return default ruff scan roots."""
    return list(PYTHON_QUALITY_RUFF_SCOPE)


def _collect_ruff_targets(
    root: Path,
    changed_files: Optional[List[str]],
    flags: Optional[dict],
) -> List[str]:
    """Collect ruff targets for changed-only mode."""
    if not changed_files:
        return _ruff_default_paths()
    normalized = policy_change_flags.normalize_changed(changed_files)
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
    """Return changed Python files for pydoclint."""
    return _collect_changed_python_targets(
        root, changed_files, list(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )


def _collect_docstr_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files for docstring coverage."""
    return _collect_changed_python_targets(
        root, changed_files, list(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )


def _path_under_roots(path: Path, roots: List[Path]) -> bool:
    """Return whether path belongs to any root."""
    for root in roots:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def _py36_allowed_roots(root: Path) -> List[Path]:
    """Resolve roots covered by py36 compatibility checks."""
    roots = [path.resolve() for path in package_src_paths(root)]
    for extra in PYTHON_QUALITY_PY36_EXTRA_ROOTS:
        path = (root / extra).resolve()
        if path.exists():
            roots.append(path)
    return roots


def _collect_py36_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files eligible for py36 check."""
    if not changed_files:
        return []
    allowed_roots = _py36_allowed_roots(root)
    if not allowed_roots:
        return []
    normalized = policy_change_flags.normalize_changed(changed_files)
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
    """Return changed package Python targets."""
    return _collect_changed_python_targets(
        root,
        changed_files,
        list(PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS),
    )


def _collect_process_lifecycle_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python targets relevant to lifecycle audits."""
    return _collect_changed_python_targets(
        root,
        changed_files,
        _PROCESS_LIFECYCLE_TARGET_DIRS,
    )


def _collect_module_dependency_contract_targets(
    root: Path,
    changed_files: Optional[List[str]],
) -> List[str]:
    """Return changed package Python targets for module-dependency checks."""
    return _collect_changed_package_python_targets(root, changed_files)


def _collect_changed_python_targets(
    root: Path,
    changed_files: Optional[List[str]],
    roots: Sequence[str],
) -> List[str]:
    """Return changed Python targets under provided roots."""
    if not changed_files:
        return []
    normalized = policy_change_flags.normalize_changed(changed_files)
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
    """Return changed markdown files that still exist."""
    if not changed_files:
        return []
    normalized = policy_change_flags.normalize_changed(changed_files)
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
    """Return changed markdown files relevant to the guidelines-link audit."""
    markdown_targets = _collect_markdown_targets(root, changed_files)
    return [
        path for path in markdown_targets if not path.startswith(_GUIDELINES_LINK_SKIP_PREFIXES)
    ]


def _include_changes_md(policy_mode: str) -> bool:
    """Return whether policy includes markdown within OpenSpec change folders."""
    return get_env_bool(
        POLICY_CHANGES_MD_ENV,
        default=policy_mode in ('full', 'scheduled'),
    )


def _filter_markdown_targets(markdown_targets: List[str], *, include_changes: bool) -> List[str]:
    """Filter markdown targets according to include-changes policy."""
    if include_changes:
        return markdown_targets
    return [path for path in markdown_targets if not path.startswith('openspec/changes/')]


def _collect_bom_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return text files for BOM checks."""
    if not changed_files:
        return []
    normalized = policy_change_flags.normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not policy_change_flags.is_text_path(path):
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
    """Return True when target list is safe for inline CLI args on any platform."""
    if not targets:
        return True
    total_len = sum(len(path) for path in targets) + len(targets) * 2
    return not (len(targets) > MAX_INLINE_TARGETS or total_len > MAX_INLINE_TARGETS_LEN)


def __getattr__(name: str):
    """Expose stable target helpers without public alias shims."""
    if name in {
        'collect_bom_targets',
        'collect_changed_package_python_targets',
        'collect_compat_import_targets',
        'collect_doc_registry_sync_targets',
        'collect_docstr_targets',
        'collect_guidelines_link_targets',
        'collect_markdown_targets',
        'collect_module_dependency_contract_targets',
        'collect_package_import_contract_targets',
        'collect_process_lifecycle_targets',
        'collect_pydoclint_targets',
        'collect_py36_targets',
        'collect_resource_uri_targets',
        'collect_ruff_targets',
        'collect_script_private_access_targets',
        'filter_markdown_targets',
        'include_changes_md',
        'requires_full_compat_import_scan',
        'requires_full_doc_registry_sync_scan',
        'requires_full_module_dependency_contracts_scan',
        'requires_full_package_import_contracts_scan',
        'requires_full_resource_uri_scan',
        'requires_full_script_private_access_scan',
        'ruff_default_paths',
        'should_inline_targets',
    }:
        return globals()['_' + name]
    raise AttributeError(name)


# ============================================================================
# Module State
# ============================================================================

globals()['collect_bom_targets'] = _collect_bom_targets
globals()['collect_changed_package_python_targets'] = _collect_changed_package_python_targets
globals()['collect_compat_import_targets'] = _collect_compat_import_targets
globals()['collect_doc_registry_sync_targets'] = _collect_doc_registry_sync_targets
globals()['collect_docstr_targets'] = _collect_docstr_targets
globals()['collect_guidelines_link_targets'] = _collect_guidelines_link_targets
globals()['collect_markdown_targets'] = _collect_markdown_targets
globals()['collect_module_dependency_contract_targets'] = (
    _collect_module_dependency_contract_targets
)
globals()['collect_package_import_contract_targets'] = _collect_package_import_contract_targets
globals()['collect_process_lifecycle_targets'] = _collect_process_lifecycle_targets
globals()['collect_pydoclint_targets'] = _collect_pydoclint_targets
globals()['collect_py36_targets'] = _collect_py36_targets
globals()['collect_resource_uri_targets'] = _collect_resource_uri_targets
globals()['collect_ruff_targets'] = _collect_ruff_targets
globals()['collect_script_private_access_targets'] = _collect_script_private_access_targets
globals()['filter_markdown_targets'] = _filter_markdown_targets
globals()['include_changes_md'] = _include_changes_md
globals()['requires_full_compat_import_scan'] = _requires_full_compat_import_scan
globals()['requires_full_doc_registry_sync_scan'] = _requires_full_doc_registry_sync_scan
globals()['requires_full_module_dependency_contracts_scan'] = (
    _requires_full_module_dependency_contracts_scan
)
globals()['requires_full_package_import_contracts_scan'] = (
    _requires_full_package_import_contracts_scan
)
globals()['requires_full_resource_uri_scan'] = _requires_full_resource_uri_scan
globals()['requires_full_script_private_access_scan'] = _requires_full_script_private_access_scan
globals()['ruff_default_paths'] = _ruff_default_paths
globals()['should_inline_targets'] = _should_inline_targets
