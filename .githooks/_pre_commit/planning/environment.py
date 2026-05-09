"""Private pre-commit planning environment helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

import _hook.runtime.changed_scope as hook_changed_scope
from _hook.repo.surfaces.settings import load_repo_hook_settings_module

from _pre_commit.planning.config import _pre_commit_profile_is_full

# ============================================================================
# Types and Constants
# ============================================================================

hook_settings = load_repo_hook_settings_module('hints')

# ============================================================================
# Private Helpers
# ============================================================================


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
    repo_root: Optional[Path] = None,
    governance_manifest_rel_path: Optional[str] = None,
    governance_manifest_env: Optional[str] = None,
    heavy_hook_ids: Sequence[str],
) -> Dict[str, str]:
    """Build environment for pre-commit runs with default fast-lane skips."""
    env = hook_changed_scope._build_control_plane_runtime_env(
        root=repo_root,
        governance_manifest_rel_path=governance_manifest_rel_path,
        governance_manifest_env=governance_manifest_env,
        require_governance_facts=True,
    )
    if not _pre_commit_profile_is_full():
        env['SKIP'] = _merged_skip_value(
            str(env.get('SKIP', '') or ''),
            heavy_hook_ids,
        )
        sys.stdout.write(
            '[pre-commit] fast lane: skipped heavy hooks '
            f'({", ".join(heavy_hook_ids)}). '
            'Set '
            f'{hook_settings.hook_hint("commit", "full")} '
            'to enforce all hooks in pre-commit.\n'
        )
    return env


def _build_semantic_gate_env(
    *,
    repo_root: Optional[Path] = None,
    governance_manifest_rel_path: Optional[str] = None,
    governance_manifest_env: Optional[str] = None,
) -> Dict[str, str]:
    """Build environment for semantic changed-scope gate runs."""
    return hook_changed_scope._build_control_plane_runtime_env(
        root=repo_root,
        governance_manifest_rel_path=governance_manifest_rel_path,
        governance_manifest_env=governance_manifest_env,
        require_governance_facts=True,
    )
