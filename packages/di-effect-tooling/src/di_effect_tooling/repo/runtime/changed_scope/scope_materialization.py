"""Runtime changed-scope materialization helpers.

Responsibility: resolve canonical changed paths and persist governance facts for runtime
frontloading.
Usage: import from runtime front doors that must materialize governance facts without crossing
package-layer boundaries.
Boundary: scope resolution and governance-facts manifest writes only; env binding and CLI surfaces
stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.process.control_plane_authority as control_plane_authority
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.process.changed_scope import is_volatile_changed_scope_artifact_path
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest import (
    materialize_resolved_governance_facts_manifest,
)
from di_effect_tooling.repo.runtime.changed_scope.resolution import control_plane_manifest_requested
from di_effect_tooling.repo.runtime.changed_scope.resolution import (
    load_changed_scope_paths as load_control_plane_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.resolution import (
    load_frontloaded_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.skill_activation.model.scope import normalize_paths

# ============================================================================
# Types and Constants
# ============================================================================

# Governance facts describe the live target scope. Deleted paths have no target-side
# activation contract and are therefore excluded from the materialized scope.
_DIFF_FILTER = 'ACMRT'
_NULL_SHA = '0' * 40

# ============================================================================
# Public API
# ============================================================================


def resolve_changed_scope_paths(
    root: Path,
    *,
    paths: Sequence[object] = (),
    base: str | None = None,
    head: str | None = None,
    working_tree_scope: bool = False,
    include_untracked: bool = False,
    merge_base: bool = False,
) -> tuple[str, ...]:
    """Resolve one canonical changed scope for governance-facts materialization."""
    normalized_paths = _filter_volatile_changed_scope_artifact_paths(normalize_paths(paths))
    if normalized_paths:
        return normalized_paths

    if working_tree_scope:
        return _resolve_working_tree_scope(root, include_untracked=include_untracked)

    base_ref = _normalize_git_ref(base)
    head_ref = _normalize_git_ref(head)
    if base_ref is None and head_ref is None:
        return _resolve_working_tree_scope(root, include_untracked=include_untracked)
    return _resolve_git_diff_scope(
        root, base=base_ref, head=head_ref or 'HEAD', merge_base=merge_base
    )


def load_bound_changed_scope_paths(
    root: Path,
    *,
    env: Mapping[str, str] | None = None,
) -> tuple[str, ...] | None:
    """Load changed scope from a bound control-plane transport without git fallback."""
    scope = load_control_plane_changed_scope_paths(root, env=env)
    if scope is None:
        return None
    return _filter_volatile_changed_scope_artifact_paths(normalize_paths(scope))


def require_frontloaded_changed_scope_paths(
    root: Path,
    *,
    env: Mapping[str, str] | None = None,
) -> tuple[str, ...]:
    """Load changed scope only from authoritative front-loaded governance facts."""
    return _filter_volatile_changed_scope_artifact_paths(
        normalize_paths(load_frontloaded_changed_scope_paths(root, env=env))
    )


def resolve_explicit_governance_facts_changed_scope_paths(
    root: Path,
    manifest_path: str,
) -> tuple[str, ...]:
    """Resolve changed scope from one explicit governance-facts manifest."""
    try:
        changed_scope = load_bound_changed_scope_paths(
            root,
            env=control_plane_authority.governance_facts_binding_env(manifest_path),
        )
    except RuntimeError as exc:
        message = f'governance-facts manifest is invalid: {exc}'
        raise RuntimeError(message) from exc
    if changed_scope is None:
        raise RuntimeError('governance-facts manifest did not resolve any changed scope')
    return changed_scope


def resolve_effective_changed_scope_paths(
    root: Path,
    *,
    env: Mapping[str, str] | None = None,
    include_untracked: bool = True,
    allow_working_tree_fallback: bool = True,
) -> tuple[str, ...] | None:
    """Resolve effective changed scope, preferring bound control-plane facts over git."""
    env_mapping = os.environ if env is None else env
    bound_scope = load_bound_changed_scope_paths(root, env=env_mapping)
    if bound_scope is not None:
        return bound_scope
    if (
        not allow_working_tree_fallback
        or env is not None
        or control_plane_manifest_requested(env=env_mapping)
    ):
        return None
    try:
        return resolve_changed_scope_paths(
            root,
            working_tree_scope=True,
            include_untracked=include_untracked,
        )
    except RuntimeError:
        return None


def materialize_changed_scope_governance_facts(
    root: Path,
    *,
    output_path: str | Path,
    paths: Sequence[object] = (),
    base: str | None = None,
    head: str | None = None,
    working_tree_scope: bool = False,
    include_untracked: bool = False,
    merge_base: bool = False,
) -> tuple[dict[str, object], str]:
    """Validate one changed scope and persist one canonical governance-facts manifest."""
    scope_paths = resolve_changed_scope_paths(
        root,
        paths=paths,
        base=base,
        head=head,
        working_tree_scope=working_tree_scope,
        include_untracked=include_untracked,
        merge_base=merge_base,
    )
    return materialize_resolved_governance_facts_manifest(
        root,
        paths=scope_paths,
        output_path=output_path,
        enforce_repo_closure=False,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_git_ref(value: str | None) -> str | None:
    token = str(value or '').strip()
    if not token or token == _NULL_SHA:
        return None
    return token


def _resolve_working_tree_scope(root: Path, *, include_untracked: bool) -> tuple[str, ...]:
    scope = git_changed_files(
        root,
        base=None,
        head=None,
        include_untracked=include_untracked,
        allow_bound_scope=False,
    )
    if scope is None:
        raise RuntimeError('failed to resolve changed-scope paths from working tree state')
    return _filter_volatile_changed_scope_artifact_paths(normalize_paths(scope))


def _resolve_git_diff_scope(
    root: Path,
    *,
    base: str | None,
    head: str,
    merge_base: bool,
) -> tuple[str, ...]:
    resolved_base = base if base and git_ref_exists(root, base) else None
    if not git_ref_exists(root, head):
        message = f'failed to resolve changed-scope paths: head ref does not exist: {head}'
        raise RuntimeError(message)
    command = _diff_command(resolved_base, head, merge_base=merge_base)
    result = run_command(
        command,
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )
    if not command_ok(result):
        raise RuntimeError('failed to resolve changed-scope paths from git diff')
    return _filter_volatile_changed_scope_artifact_paths(
        normalize_paths(command_stdout(result).splitlines())
    )


def _filter_volatile_changed_scope_artifact_paths(paths: Sequence[str]) -> tuple[str, ...]:
    return tuple(path for path in paths if not is_volatile_changed_scope_artifact_path(path))


def _between_refs_command(base: str, head: str) -> tuple[str, ...]:
    return (
        'git',
        'diff',
        '--name-only',
        f'--diff-filter={_DIFF_FILTER}',
        base,
        head,
    )


def _merge_base_diff_command(base: str, head: str) -> tuple[str, ...]:
    return (
        'git',
        'diff',
        '--name-only',
        f'--diff-filter={_DIFF_FILTER}',
        f'{base}...{head}',
    )


def _diff_command(
    resolved_base: str | None,
    head: str,
    *,
    merge_base: bool,
) -> tuple[str, ...]:
    if resolved_base is None:
        return _root_diff_command(head)
    if merge_base:
        return _merge_base_diff_command(resolved_base, head)
    return _between_refs_command(resolved_base, head)


def _root_diff_command(head: str) -> tuple[str, ...]:
    return (
        'git',
        'diff-tree',
        '--root',
        '--no-commit-id',
        '--name-only',
        f'--diff-filter={_DIFF_FILTER}',
        '-r',
        head,
    )
