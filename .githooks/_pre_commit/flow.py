#!/usr/bin/env python
"""Private pre-commit planning and environment helpers.

Responsibility: centralize fast-lane config resolution, skip-env construction, and step planning.
Usage: imported only by the sibling pre-commit entrypoint.
Boundary: pure env/config resolution and in-memory plan construction only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import sys
from importlib import util
from pathlib import Path
from typing import Dict
from typing import FrozenSet
from typing import List
from typing import Optional
from typing import Sequence

from _hook.repo_loaders import load_execution_boundary_policy
from _hook.steps import build_hook_step

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_TRUE_TOKENS = {'1', 'true', 'yes', 'on'}

# ============================================================================
# Private Helpers
# ============================================================================


def _pre_commit_host_safe_step_ids() -> FrozenSet[str]:
    """Return the current-worktree set of host-safe pre-commit step ids."""
    module = load_execution_boundary_policy()
    raw = getattr(module, 'PRE_COMMIT_HOST_SAFE_STEPS', ())
    return frozenset(str(step).strip() for step in raw if str(step).strip())


def _env_enabled(name: str, *, default: bool = False) -> bool:
    """Return normalized boolean for one environment flag."""
    raw = str(os.environ.get(name, '') or '').strip().lower()
    if not raw:
        return default
    return raw in _TRUE_TOKENS


def _pre_commit_command() -> Optional[List[str]]:
    """Return a pre-commit invocation command if available."""
    if util.find_spec('pre_commit') is not None:
        return [sys.executable, '-m', 'pre_commit']
    if shutil.which('pre-commit'):
        return ['pre-commit']
    return None


def _resolve_pre_commit_config_path(
    repo_root: Path,
    *,
    fast_config_relative: Path,
    enforce_heavy_env: str,
    enforce_doc_heavy_env: str,
) -> Path:
    """Return the fast-lane config by default and fall back to the full config."""
    root_config = repo_root / '.pre-commit-config.yaml'
    fast_config = repo_root / fast_config_relative
    enforce_heavy = _env_enabled(enforce_heavy_env, default=False) or _env_enabled(
        enforce_doc_heavy_env,
        default=False,
    )
    if not enforce_heavy and fast_config.exists():
        return fast_config
    return root_config


def _use_scoped_pre_commit_runner(config_path: Path, *, fast_config_relative: Path) -> bool:
    """Return whether the fast scoped runner should execute this config."""
    return config_path.name == fast_config_relative.name


def _docker_pre_commit_config_arg(repo_root: Path, config_path: Path) -> str:
    """Return a docker-friendly config path rooted at the mounted repository."""
    try:
        return config_path.relative_to(repo_root).as_posix()
    except ValueError:
        return config_path.as_posix()


def _can_scope_autofix_retry(output: str) -> bool:
    """Return whether every failed hook block reflects hook-applied file fixes only."""
    failed_blocks = 0
    in_failed_block = False
    block_has_autofix_marker = False
    for raw_line in str(output or '').splitlines():
        line = str(raw_line or '').rstrip()
        if line.endswith(('Passed', 'Skipped', 'Failed')):
            if in_failed_block:
                failed_blocks += 1
                if not block_has_autofix_marker:
                    return False
            in_failed_block = line.endswith('Failed')
            block_has_autofix_marker = False
            continue
        if in_failed_block and 'files were modified by this hook' in line:
            block_has_autofix_marker = True
    if in_failed_block:
        failed_blocks += 1
        if not block_has_autofix_marker:
            return False
    return failed_blocks > 0


def _merged_skip_value(existing: str, extra_hooks: Sequence[str]) -> str:
    """Merge the existing skip list with additional hook identifiers."""
    merged = {token.strip() for token in existing.split(',') if token.strip()}
    merged.update(extra_hooks)
    return ','.join(sorted(merged))


def _merge_unique_paths(paths: Sequence[str], extra_paths: Sequence[str]) -> List[str]:
    """Return a stable path scope with extras appended once."""
    merged: List[str] = []
    seen = set()
    for raw in [*paths, *extra_paths]:
        token = str(raw or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        merged.append(token)
    return merged


def _has_unstaged_overlap(staged_paths: Sequence[str], unstaged_paths: Sequence[str]) -> bool:
    """Return whether staged scope overlaps with unstaged working-tree paths."""
    unstaged = {str(path or '').strip() for path in unstaged_paths if str(path or '').strip()}
    return any(str(path or '').strip() in unstaged for path in staged_paths)


def _build_pre_commit_env(
    *,
    manifest_rel_path: Optional[str],
    manifest_env: str,
    enforce_heavy_env: str,
    enforce_doc_heavy_env: str,
    skip_heavy_env: str,
    skip_doc_heavy_env: str,
    heavy_hook_ids: Sequence[str],
) -> Dict[str, str]:
    """Build environment for pre-commit runs with default fast-lane skips."""
    env = dict(os.environ)
    if manifest_rel_path:
        env[manifest_env] = manifest_rel_path
    enforce_heavy = _env_enabled(enforce_heavy_env, default=False) or _env_enabled(
        enforce_doc_heavy_env,
        default=False,
    )
    skip_heavy = _env_enabled(skip_heavy_env, default=not enforce_heavy)
    skip_doc_heavy = _env_enabled(skip_doc_heavy_env, default=skip_heavy)
    if skip_doc_heavy:
        env['SKIP'] = _merged_skip_value(
            str(env.get('SKIP', '') or ''),
            heavy_hook_ids,
        )
        sys.stdout.write(
            '[pre-commit] fast lane: skipped heavy hooks '
            f'({", ".join(heavy_hook_ids)}). '
            f'Set {enforce_heavy_env}=1 to enforce all hooks in pre-commit.\n'
        )
    return env


def _build_universal_gate_env(
    *,
    manifest_rel_path: Optional[str],
    manifest_env: str,
) -> Dict[str, str]:
    """Build environment for universal gate observe runs."""
    env = dict(os.environ)
    if manifest_rel_path:
        env[manifest_env] = manifest_rel_path
    return env


def _build_pre_commit_steps(
    *,
    staged_paths: Sequence[str],
    config_exists: bool,
    root_artifact_required: bool,
    universal_gate_enforced: bool,
    universal_gate_enforce_env: str,
) -> List[dict]:
    """Build the pre-commit execution plan."""

    def _host_safe(step_id: str) -> bool:
        return str(step_id or '').strip() in _pre_commit_host_safe_step_ids()

    has_staged_paths = bool(staged_paths)
    semantic_enabled = bool(config_exists and has_staged_paths)
    if not has_staged_paths:
        semantic_detail = 'no staged files'
        mirror_detail = 'no staged files'
    elif not config_exists:
        semantic_detail = 'missing .pre-commit-config.yaml'
        mirror_detail = (
            f'enforced via {universal_gate_enforce_env}=1'
            if universal_gate_enforced
            else 'observe-only semantic routing'
        )
    else:
        semantic_detail = 'staged scope present'
        mirror_detail = (
            f'enforced via {universal_gate_enforce_env}=1'
            if universal_gate_enforced
            else 'observe-only semantic routing'
        )
    return [
        build_hook_step(
            step_id='root_artifact_heal',
            label='root artifact heal',
            group='fix',
            enabled=root_artifact_required,
            detail='cache expired or forced' if root_artifact_required else 'fresh cache',
            host_safe=_host_safe('root_artifact_heal'),
            stage_key='root_artifact',
        ),
        build_hook_step(
            step_id='root_artifact_policy',
            label='root artifact policy',
            group='structural',
            enabled=root_artifact_required,
            detail='cache expired or forced' if root_artifact_required else 'fresh cache',
            host_safe=_host_safe('root_artifact_policy'),
            stage_key='root_artifact',
        ),
        build_hook_step(
            step_id='universal_gate_mirror',
            label='universal gate mirror',
            group='semantic',
            enabled=has_staged_paths,
            detail=mirror_detail,
            host_safe=_host_safe('universal_gate_mirror'),
            shared_shadow_safe=True,
            stage_key='hook_stage',
        ),
        build_hook_step(
            step_id='pre_commit_hook_stage',
            label='pre-commit hook stage',
            group='semantic',
            enabled=semantic_enabled,
            detail=semantic_detail,
            host_safe=_host_safe('pre_commit_hook_stage'),
            shared_shadow_safe=True,
            stage_key='hook_stage',
        ),
    ]
