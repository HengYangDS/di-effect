"""Repository Git hook layout constants and path classifiers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple
from typing import Union

# ============================================================================
# Types and Constants
# ============================================================================

GITHOOKS_DIRNAME = '.githooks'
_GITHOOK_EXTENSIONLESS_ENTRYPOINT_NAMES = (
    'commit-msg',
    'post-checkout',
    'post-merge',
    'post-rewrite',
    'pre-commit',
    'pre-push',
    'prepare-commit-msg',
)
GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS = tuple(
    Path(GITHOOKS_DIRNAME) / name for name in _GITHOOK_EXTENSIONLESS_ENTRYPOINT_NAMES
)
GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS = tuple(
    path.as_posix() for path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
)
_GITHOOK_FAMILY_NAMESPACE_NAMES = (
    '_branch_cleanup',
    '_commit_msg',
    '_post_checkout',
    '_pre_commit',
    '_pre_push',
    '_prepare_commit_msg',
)
_GITHOOK_FAMILY_NAMESPACE_PATHS = tuple(
    Path(GITHOOKS_DIRNAME) / name for name in _GITHOOK_FAMILY_NAMESPACE_NAMES
)
_GITHOOK_SHARED_SUPPORT_NAMESPACE_NAMES = ('_hook',)
_GITHOOK_SHARED_SUPPORT_NAMESPACE_PATHS = tuple(
    Path(GITHOOKS_DIRNAME) / name for name in _GITHOOK_SHARED_SUPPORT_NAMESPACE_NAMES
)
_GITHOOK_SHARED_SUPPORT_PACKAGE_RELATIVE_PATHS = (
    Path('planning'),
    Path('repo'),
    Path('repo') / 'surfaces',
    Path('runtime'),
    Path('worktree'),
)
_GITHOOK_SHARED_SUPPORT_PACKAGE_PATHS = tuple(
    _GITHOOK_SHARED_SUPPORT_NAMESPACE_PATHS[0] / relative_path
    for relative_path in _GITHOOK_SHARED_SUPPORT_PACKAGE_RELATIVE_PATHS
)
_GITHOOK_FAMILY_SUBPACKAGE_RELATIVE_PATHS = (
    Path('_pre_commit') / 'planning',
    Path('_pre_commit') / 'planning' / 'step_builders',
    Path('_pre_commit') / 'policy',
    Path('_pre_commit') / 'runtime',
    Path('_pre_commit') / 'runtime' / 'groups',
    Path('_pre_commit') / 'runtime' / 'process',
    Path('_pre_commit') / 'runtime' / 'step_runners',
    Path('_pre_push') / 'planning',
    Path('_pre_push') / 'planning' / 'step_builders',
    Path('_pre_push') / 'policy',
    Path('_pre_push') / 'runtime',
    Path('_pre_push') / 'runtime' / 'groups',
    Path('_pre_push') / 'runtime' / 'step_runners',
)
_GITHOOK_FAMILY_SUBPACKAGE_PATHS = tuple(
    Path(GITHOOKS_DIRNAME) / relative_path
    for relative_path in _GITHOOK_FAMILY_SUBPACKAGE_RELATIVE_PATHS
)
_GITHOOK_PRIVATE_NAMESPACE_NAMES = (
    *_GITHOOK_FAMILY_NAMESPACE_NAMES,
    *_GITHOOK_SHARED_SUPPORT_NAMESPACE_NAMES,
)
GITHOOK_PRIVATE_NAMESPACE_PATHS = tuple(
    Path(GITHOOKS_DIRNAME) / name for name in _GITHOOK_PRIVATE_NAMESPACE_NAMES
)
_GITHOOK_PRIVATE_PACKAGE_INIT_PATHS = tuple(
    [path / '__init__.py' for path in GITHOOK_PRIVATE_NAMESPACE_PATHS]
    + [path / '__init__.py' for path in _GITHOOK_FAMILY_SUBPACKAGE_PATHS]
    + [path / '__init__.py' for path in _GITHOOK_SHARED_SUPPORT_PACKAGE_PATHS]
)
GITHOOK_PRIVATE_PACKAGE_INIT_STRINGS = tuple(
    path.as_posix() for path in _GITHOOK_PRIVATE_PACKAGE_INIT_PATHS
)
GITHOOK_EXTENSIONLESS_SCAN_ROOTS = (Path(GITHOOKS_DIRNAME),)
_ROOTED_GITHOOK_PART_COUNT = 2
_ROOTED_GITHOOK_PRIVATE_PART_MIN_COUNT = 3
_GITHOOK_PRIVATE_NAMESPACE_PATH_BY_NAME = {
    path.name: path for path in GITHOOK_PRIVATE_NAMESPACE_PATHS
}
_GITHOOK_ROUTE_TAGS_BY_TOP_LEVEL_NAME = {
    'commit-msg': ('commit_msg', 'direct_entrypoint'),
    'post-checkout': ('post_checkout', 'direct_entrypoint'),
    'post-merge': ('branch_cleanup', 'direct_entrypoint'),
    'post-rewrite': ('branch_cleanup', 'direct_entrypoint'),
    'pre-commit': ('pre_commit', 'direct_entrypoint'),
    'pre-push': ('pre_push', 'direct_entrypoint'),
    'prepare-commit-msg': ('prepare_commit_msg', 'direct_entrypoint'),
}
_GITHOOK_ROUTE_TAGS_BY_NAMESPACE_NAME = {
    '_branch_cleanup': ('branch_cleanup',),
    '_commit_msg': ('commit_msg',),
    '_post_checkout': ('post_checkout',),
    '_pre_commit': ('pre_commit', 'runtime_entrypoint'),
    '_pre_push': ('pre_push', 'runtime_entrypoint'),
    '_prepare_commit_msg': ('prepare_commit_msg',),
}
_GITHOOK_SHARED_SUPPORT_BASE_TAGS = ('hook_shared',)
_GITHOOK_SHARED_SUPPORT_EXTRA_TAGS_BY_RELATIVE_PATH = {
    'planning/steps.py': ('hook_steps',),
    'repo/env.py': ('repo_env',),
    'repo/governance.py': ('repo_governance',),
    'repo/loading.py': ('repo_loading',),
    'repo/surfaces/command_plane.py': ('repo_command_plane',),
    'repo/surfaces/docker.py': ('repo_docker',),
    'repo/surfaces/mcp.py': ('repo_mcp',),
    'repo/surfaces/policy.py': ('repo_policy',),
    'repo/surfaces/runtime.py': ('repo_runtime',),
    'repo/surfaces/settings.py': ('repo_hook_settings',),
    'runtime/changed_scope.py': ('changed_scope',),
    'runtime/coordination.py': ('hook_coordination',),
    'worktree/primary.py': ('primary_worktree',),
}

# ============================================================================
# Public API
# ============================================================================


def githook_private_namespace_path(name: str) -> Optional[Path]:
    """Return canonical private namespace path for one tracked githook namespace name."""
    token = str(name or '').strip()
    if not token:
        return None
    return _GITHOOK_PRIVATE_NAMESPACE_PATH_BY_NAME.get(token)


def githook_surface_tags(path: Union[str, Path]) -> Tuple[str, ...]:
    """Return canonical surface tags for one tracked `.githooks` path."""
    rel_path = Path(path)
    if not rel_path.parts or rel_path.parts[0] != GITHOOKS_DIRNAME:
        return ()
    tags = ['tracked_surface']
    if len(rel_path.parts) == _ROOTED_GITHOOK_PART_COUNT:
        tags.extend(_GITHOOK_ROUTE_TAGS_BY_TOP_LEVEL_NAME.get(rel_path.name, ()))
        return _unique_tags(tags)
    namespace_name = rel_path.parts[1]
    if namespace_name == '_hook':
        tags.extend(_GITHOOK_SHARED_SUPPORT_BASE_TAGS)
        relative_key = Path(*rel_path.parts[2:]).as_posix()
        tags.extend(_GITHOOK_SHARED_SUPPORT_EXTRA_TAGS_BY_RELATIVE_PATH.get(relative_key, ()))
        return _unique_tags(tags)
    tags.extend(_GITHOOK_ROUTE_TAGS_BY_NAMESPACE_NAME.get(namespace_name, ()))
    return _unique_tags(tags)


def is_extensionless_githook_entrypoint_path(path: Union[str, Path]) -> bool:
    """Return whether one repo-relative path is a tracked extensionless hook entrypoint."""
    rel_path = Path(path)
    return (
        len(rel_path.parts) == _ROOTED_GITHOOK_PART_COUNT
        and rel_path.parts[0] == GITHOOKS_DIRNAME
        and not rel_path.suffix
        and rel_path.name in _GITHOOK_EXTENSIONLESS_ENTRYPOINT_NAMES
    )


def is_top_level_githook_python_module_path(path: Union[str, Path]) -> bool:
    """Return whether one repo-relative path is a top-level `.githooks/*.py` module."""
    rel_path = Path(path)
    return (
        len(rel_path.parts) == _ROOTED_GITHOOK_PART_COUNT
        and rel_path.parts[0] == GITHOOKS_DIRNAME
        and rel_path.suffix == '.py'
    )


def is_private_githook_python_module_path(path: Union[str, Path]) -> bool:
    """Return whether one repo-relative path is a private `.githooks/**/*.py` module."""
    rel_path = Path(path)
    return (
        len(rel_path.parts) >= _ROOTED_GITHOOK_PRIVATE_PART_MIN_COUNT
        and rel_path.parts[0] == GITHOOKS_DIRNAME
        and rel_path.parts[1] in _GITHOOK_PRIVATE_NAMESPACE_NAMES
        and rel_path.suffix == '.py'
    )


def is_githook_python_module_path(path: Union[str, Path]) -> bool:
    """Return whether one repo-relative path is any tracked `.githooks` Python module path."""
    return is_top_level_githook_python_module_path(path) or is_private_githook_python_module_path(
        path
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _unique_tags(tags: List[str]) -> Tuple[str, ...]:
    rows = []
    seen = set()
    for tag in tags:
        if tag in seen:
            continue
        seen.add(tag)
        rows.append(tag)
    return tuple(rows)
