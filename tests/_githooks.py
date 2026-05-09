"""Shared `.githooks` path fixtures for focused tests."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
from types import ModuleType
from typing import Optional

from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
from di_effect_tooling.repo.layout.githooks import githook_private_namespace_path

# ============================================================================
# Public API
# ============================================================================


def load_githook_module(
    module_name: str,
    path: Path,
    *,
    prepend_sys_path: Optional[Path] = None,
) -> ModuleType:
    """Load one `.githooks` Python module from its canonical tracked path."""
    added = None
    if prepend_sys_path is not None:
        candidate = str(prepend_sys_path)
        if candidate not in sys.path:
            sys.path.insert(0, candidate)
            added = candidate
    try:
        loader = SourceFileLoader(module_name, str(path))
        spec = importlib.util.spec_from_loader(module_name, loader)
        if spec is None or spec.loader is None:
            message = f'Unable to load githook module at {path}'
            raise RuntimeError(message)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        if added is not None:
            while added in sys.path:
                sys.path.remove(added)


def load_repo_githook_module(module_name: str, path: Path) -> ModuleType:
    """Load one tracked `.githooks` module using the current repository root."""
    return load_githook_module(
        module_name,
        _repo_githook_path(path),
        prepend_sys_path=GITHOOKS_DIR_PATH,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _entrypoint_path(name: str) -> Path:
    """Return one canonical `.githooks` entrypoint path by basename."""
    for path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS:
        if path.name == name:
            return path
    message = f'missing tracked githook entrypoint: {name}'
    raise AssertionError(message)


def _execution_surface_path(entrypoint: Path) -> Path:
    """Return one canonical execution surface path for one hook entrypoint."""
    return entrypoint


def _private_module_path(namespace_name: str, relative_name: str) -> Path:
    """Return one canonical private module path under one tracked githook namespace."""
    namespace_path = githook_private_namespace_path(namespace_name)
    if namespace_path is None:
        message = f'missing tracked githook private namespace: {namespace_name}'
        raise AssertionError(message)
    return namespace_path / relative_name


def _shared_support_module_path(relative_name: str) -> Path:
    """Return one canonical shared-support module path under `.githooks/_hook/`."""
    return _private_module_path('_hook', relative_name)


def _repo_githook_path(path: Path) -> Path:
    """Resolve one tracked githook path against the current repository root."""
    return path if path.is_absolute() else GITHOOKS_DIR_PATH.parent / path


# ============================================================================
# Module State
# ============================================================================

GITHOOKS_DIR_PATH = Path(__file__).resolve().parent.parent / '.githooks'
HOOK_PLANNING_STEPS_MODULE_PATH = _shared_support_module_path('planning/steps.py')
HOOK_REPO_LOADING_MODULE_PATH = _shared_support_module_path('repo/loading.py')
HOOK_REPO_LOADING_MODULE_TEXT = HOOK_REPO_LOADING_MODULE_PATH.as_posix()
HOOK_REPO_GOVERNANCE_MODULE_PATH = _shared_support_module_path('repo/governance.py')
HOOK_REPO_ENV_MODULE_PATH = _shared_support_module_path('repo/env.py')
HOOK_REPO_ENV_MODULE_TEXT = HOOK_REPO_ENV_MODULE_PATH.as_posix()
HOOK_REPO_DOCKER_SURFACE_MODULE_PATH = _shared_support_module_path('repo/surfaces/docker.py')
HOOK_REPO_DOCKER_SURFACE_MODULE_TEXT = HOOK_REPO_DOCKER_SURFACE_MODULE_PATH.as_posix()
HOOK_REPO_POLICY_SURFACE_MODULE_PATH = _shared_support_module_path('repo/surfaces/policy.py')
HOOK_REPO_POLICY_SURFACE_MODULE_TEXT = HOOK_REPO_POLICY_SURFACE_MODULE_PATH.as_posix()
HOOK_REPO_RUNTIME_SURFACE_MODULE_PATH = _shared_support_module_path('repo/surfaces/runtime.py')
HOOK_REPO_RUNTIME_SURFACE_MODULE_TEXT = HOOK_REPO_RUNTIME_SURFACE_MODULE_PATH.as_posix()
HOOK_REPO_SETTINGS_SURFACE_MODULE_PATH = _shared_support_module_path('repo/surfaces/settings.py')
HOOK_REPO_SETTINGS_SURFACE_MODULE_TEXT = HOOK_REPO_SETTINGS_SURFACE_MODULE_PATH.as_posix()
HOOK_RUNTIME_COORDINATION_MODULE_PATH = _shared_support_module_path('runtime/coordination.py')
HOOK_WORKTREE_PRIMARY_MODULE_PATH = _shared_support_module_path('worktree/primary.py')
HOOK_WORKTREE_PRIMARY_MODULE_TEXT = HOOK_WORKTREE_PRIMARY_MODULE_PATH.as_posix()
BRANCH_CLEANUP_ENTRYPOINT_MODULE_PATH = _private_module_path('_branch_cleanup', 'entrypoint.py')
BRANCH_CLEANUP_ENTRYPOINT_MODULE_TEXT = BRANCH_CLEANUP_ENTRYPOINT_MODULE_PATH.as_posix()
COMMIT_MSG_ENTRYPOINT_PATH = _entrypoint_path('commit-msg')
COMMIT_MSG_ENTRYPOINT_TEXT = COMMIT_MSG_ENTRYPOINT_PATH.as_posix()
COMMIT_MSG_RUNTIME_ENTRYPOINT_PATH = _private_module_path('_commit_msg', 'entrypoint.py')
COMMIT_MSG_RUNTIME_ENTRYPOINT_TEXT = COMMIT_MSG_RUNTIME_ENTRYPOINT_PATH.as_posix()
POST_CHECKOUT_ENTRYPOINT_PATH = _entrypoint_path('post-checkout')
POST_CHECKOUT_ENTRYPOINT_TEXT = POST_CHECKOUT_ENTRYPOINT_PATH.as_posix()
POST_CHECKOUT_RUNTIME_ENTRYPOINT_PATH = _private_module_path('_post_checkout', 'entrypoint.py')
POST_CHECKOUT_RUNTIME_ENTRYPOINT_TEXT = POST_CHECKOUT_RUNTIME_ENTRYPOINT_PATH.as_posix()
POST_MERGE_ENTRYPOINT_PATH = _entrypoint_path('post-merge')
POST_MERGE_ENTRYPOINT_TEXT = POST_MERGE_ENTRYPOINT_PATH.as_posix()
POST_REWRITE_ENTRYPOINT_PATH = _entrypoint_path('post-rewrite')
POST_REWRITE_ENTRYPOINT_TEXT = POST_REWRITE_ENTRYPOINT_PATH.as_posix()
PRE_COMMIT_ENTRYPOINT_PATH = _entrypoint_path('pre-commit')
PRE_COMMIT_ENTRYPOINT_TEXT = PRE_COMMIT_ENTRYPOINT_PATH.as_posix()
PRE_COMMIT_RUNTIME_ENTRYPOINT_PATH = _private_module_path('_pre_commit', 'entrypoint.py')
PRE_COMMIT_RUNTIME_ENTRYPOINT_TEXT = PRE_COMMIT_RUNTIME_ENTRYPOINT_PATH.as_posix()
PREPARE_COMMIT_MSG_ENTRYPOINT_PATH = _entrypoint_path('prepare-commit-msg')
PREPARE_COMMIT_MSG_ENTRYPOINT_TEXT = PREPARE_COMMIT_MSG_ENTRYPOINT_PATH.as_posix()
PREPARE_COMMIT_MSG_RUNTIME_ENTRYPOINT_PATH = _private_module_path(
    '_prepare_commit_msg',
    'entrypoint.py',
)
PREPARE_COMMIT_MSG_RUNTIME_ENTRYPOINT_TEXT = PREPARE_COMMIT_MSG_RUNTIME_ENTRYPOINT_PATH.as_posix()
PRE_PUSH_ENTRYPOINT_PATH = _entrypoint_path('pre-push')
PRE_PUSH_ENTRYPOINT_TEXT = PRE_PUSH_ENTRYPOINT_PATH.as_posix()
PRE_PUSH_RUNTIME_ENTRYPOINT_PATH = _private_module_path('_pre_push', 'entrypoint.py')
PRE_PUSH_RUNTIME_ENTRYPOINT_TEXT = PRE_PUSH_RUNTIME_ENTRYPOINT_PATH.as_posix()
COMMIT_MSG_EXECUTION_SURFACE_PATH = _execution_surface_path(COMMIT_MSG_ENTRYPOINT_PATH)
POST_CHECKOUT_EXECUTION_SURFACE_PATH = _execution_surface_path(POST_CHECKOUT_ENTRYPOINT_PATH)
PREPARE_COMMIT_MSG_EXECUTION_SURFACE_PATH = _execution_surface_path(
    PREPARE_COMMIT_MSG_ENTRYPOINT_PATH
)
