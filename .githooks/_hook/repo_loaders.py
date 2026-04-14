#!/usr/bin/env python
"""Hook-safe loaders for repository Python modules from the active worktree.

Responsibility: load selected repo helper modules from the current worktree without relying on ambient editable-install state.
Usage: import lazy loader functions from git-hook helpers and entrypoints.
Boundary: mutates ``sys.path`` only within temporary loader scopes.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from types import ModuleType
from typing import Iterator
from typing import List

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_branch_promotion_evaluator',
    'load_branch_promotion_policy',
    'load_docker_exec_module',
    'load_execution_boundary_policy',
    'load_shadow_env_module',
    'load_stdlib_text_module',
]

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parents[2]
_TOOLING_SRC = _REPO_ROOT / 'packages' / 'di-effect-tooling' / 'src'
_STDLIB_SRC = _REPO_ROOT / 'packages' / 'di-effect-stdlib' / 'src'

# ============================================================================
# Public API
# ============================================================================


def load_branch_promotion_evaluator() -> ModuleType:
    """Return the current-worktree branch-promotion evaluator module."""
    return _load_repo_module(
        module_name='_hook_repo_branch_promotion_evaluator',
        module_path=_TOOLING_SRC
        / 'di_effect_tooling'
        / 'repo'
        / 'branch_promotion'
        / 'evaluator.py',
    )


def load_branch_promotion_policy() -> ModuleType:
    """Return the current-worktree branch-promotion policy module."""
    return _load_repo_module(
        module_name='_hook_repo_branch_promotion_policy',
        module_path=_TOOLING_SRC / 'di_effect_tooling' / 'repo' / 'branch_promotion' / 'policy.py',
    )


def load_docker_exec_module() -> ModuleType:
    """Return the current-worktree Docker exec helper module."""
    return _load_repo_module(
        module_name='_hook_repo_docker_exec',
        module_path=_TOOLING_SRC / 'di_effect_tooling' / 'repo' / 'docker_exec.py',
    )


def load_execution_boundary_policy() -> ModuleType:
    """Return the current-worktree execution-boundary policy module."""
    return _load_repo_module(
        module_name='_hook_repo_execution_boundary_policy',
        module_path=_TOOLING_SRC / 'di_effect_tooling' / 'repo' / 'execution_boundary_policy.py',
    )


def load_shadow_env_module() -> ModuleType:
    """Return the current-worktree Docker shadow env helper module."""
    return _load_repo_module(
        module_name='_hook_repo_shadow_env',
        module_path=_TOOLING_SRC / 'di_effect_tooling' / 'repo' / 'shadow_env.py',
    )


def load_stdlib_text_module() -> ModuleType:
    """Return the current-worktree repo stdlib text helpers module."""
    return _load_repo_module(
        module_name='_hook_repo_stdlib_text',
        module_path=_STDLIB_SRC / 'di_effect_stdlib' / 'io' / 'text.py',
    )


# ============================================================================
# Private Helpers
# ============================================================================


@lru_cache(maxsize=None)
def _load_repo_module(*, module_name: str, module_path: Path) -> ModuleType:
    """Load one repo module by absolute path under a temporary current-worktree import scope."""
    with _repo_import_scope():
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        if spec is None or spec.loader is None:
            message = 'Unable to load repo hook dependency: {0}'.format(module_path)
            raise ImportError(message)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


@contextmanager
def _repo_import_scope() -> Iterator[None]:
    """Temporarily prepend the current worktree repo root and package ``src`` paths to ``sys.path``."""
    inserted: List[str] = []
    for path in reversed(_repo_import_paths()):
        if path not in sys.path:
            sys.path.insert(0, path)
            inserted.append(path)
    try:
        yield
    finally:
        for path in inserted:
            while path in sys.path:
                sys.path.remove(path)


def _repo_import_paths() -> List[str]:
    """Return the canonical current-worktree import paths for hook-side repo module loading."""
    paths = [str(_REPO_ROOT)]
    packages_dir = _REPO_ROOT / 'packages'
    if not packages_dir.is_dir():
        return paths
    for entry in sorted(packages_dir.iterdir()):
        src = entry / 'src'
        if src.is_dir():
            paths.append(str(src))
    return paths
