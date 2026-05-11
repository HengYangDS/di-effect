"""Fast-forward helpers for managed branch promotion.

Responsibility: validate and optionally push fast-forward-only updates between managed refs.
Usage: import from package-owned CLI surfaces and focused unit tests.
Boundary: executes local git fetch/push commands only; no merge commits.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.git.commands.graph import git_is_ancestor
from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.git.commands.refs import resolve_remote_default_branch
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import require_command_ok

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_SOURCE_CANDIDATES = ('origin/dev', 'origin/develop', 'dev', 'develop')

# ============================================================================
# Public API
# ============================================================================


@frozen
class FastForwardSyncResult:
    """Structured outcome for one managed fast-forward synchronization."""

    source_ref: str
    target_ref: str
    source_sha: str
    target_sha: str
    target_branch: str
    already_aligned: bool
    pushed: bool


def fast_forward_managed_branch(
    root: Path,
    *,
    source_ref: Optional[str] = None,
    target_ref: Optional[str] = None,
    push: bool = True,
    env: Optional[Mapping[str, str]] = None,
) -> FastForwardSyncResult:
    """Fast-forward one managed target branch from one managed source ref."""
    fetch_result = _run_git(root, ['fetch', '--prune', 'origin'], capture_output=True)
    require_command_ok(
        fetch_result,
        'fetch refs before syncing managed branches',
        default_detail='git fetch failed',
    )

    resolved_source = _normalize_ref(source_ref) or resolve_default_source_ref(root)
    if not resolved_source:
        raise ValueError(
            'Unable to resolve source ref automatically; pass --source '
            '(for example origin/dev or origin/develop).'
        )
    resolved_target = _normalize_ref(target_ref) or resolve_default_target_ref(root)
    if not resolved_target:
        raise ValueError(
            'Unable to resolve target ref automatically; pass --target '
            '(for example origin/<default-branch>).'
        )

    source_sha = _rev_parse(root, resolved_source)
    target_sha = _rev_parse(root, resolved_target)
    if not source_sha or not target_sha:
        raise RuntimeError('Unable to resolve source/target refs.')

    target_branch = strip_remote_ref(resolved_target)
    if source_sha == target_sha:
        return FastForwardSyncResult(
            source_ref=resolved_source,
            target_ref=resolved_target,
            source_sha=source_sha,
            target_sha=target_sha,
            target_branch=target_branch,
            already_aligned=True,
            pushed=False,
        )

    if not git_is_ancestor(
        root,
        older=resolved_target,
        newer=resolved_source,
        run_git_fn=_run_git,
    ):
        raise RuntimeError('Target is not an ancestor of source; fast-forward blocked.')

    if not push:
        return FastForwardSyncResult(
            source_ref=resolved_source,
            target_ref=resolved_target,
            source_sha=source_sha,
            target_sha=target_sha,
            target_branch=target_branch,
            already_aligned=False,
            pushed=False,
        )

    push_url = resolve_push_url(env)
    if not push_url:
        raise ValueError(
            'Missing CI_REPOSITORY_URL/CI_PUSH_TOKEN/CI_JOB_TOKEN; cannot push updates.'
        )
    push_ref = f'{resolved_source}:refs/heads/{target_branch}'
    push_result = _run_git(root, ['push', push_url, push_ref], capture_output=True)
    require_command_ok(
        push_result,
        'push fast-forward update to remote',
        default_detail='git push failed',
    )
    return FastForwardSyncResult(
        source_ref=resolved_source,
        target_ref=resolved_target,
        source_sha=source_sha,
        target_sha=target_sha,
        target_branch=target_branch,
        already_aligned=False,
        pushed=True,
    )


def resolve_default_source_ref(root: Path) -> Optional[str]:
    """Return the first tracked integration source ref that exists locally."""
    for candidate in _DEFAULT_SOURCE_CANDIDATES:
        if git_ref_exists(root, candidate):
            return candidate
    return None


def resolve_default_target_ref(root: Path) -> Optional[str]:
    """Return the tracked remote default branch ref when it exists locally."""
    remote_default = resolve_remote_default_branch(root)
    if remote_default and git_ref_exists(root, remote_default):
        return remote_default
    return None


def resolve_push_url(env: Optional[Mapping[str, str]] = None) -> Optional[str]:
    """Resolve the authenticated push URL from CI environment variables."""
    env_map = env or os.environ
    repo_url = str(env_map.get('CI_REPOSITORY_URL') or '').strip()
    if repo_url:
        return repo_url
    push_token = str(env_map.get('CI_PUSH_TOKEN') or '').strip()
    if push_token:
        host = str(env_map.get('CI_SERVER_HOST') or '').strip()
        project = str(env_map.get('CI_PROJECT_PATH') or '').strip()
        if host and project:
            return f'https://oauth2:{push_token}@{host}/{project}.git'
    job_token = str(env_map.get('CI_JOB_TOKEN') or '').strip()
    if job_token:
        host = str(env_map.get('CI_SERVER_HOST') or '').strip()
        project = str(env_map.get('CI_PROJECT_PATH') or '').strip()
        if host and project:
            return f'https://gitlab-ci-token:{job_token}@{host}/{project}.git'
    return None


def strip_remote_ref(ref: str) -> str:
    """Return the branch token without remote or ref-prefix metadata."""
    token = str(ref or '').strip()
    if token.startswith('refs/heads/'):
        return token[len('refs/heads/') :]
    if '/' in token:
        return token.split('/', 1)[1]
    return token


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_ref(value: Optional[str]) -> Optional[str]:
    token = str(value or '').strip()
    return token or None


def _run_git(root: Path, args: List[str], *, capture_output: bool = False) -> object:
    return run_command(
        ['git', *args],
        cwd=root,
        capture_output=capture_output,
        encoding='utf-8',
    )


def _rev_parse(root: Path, ref: str) -> Optional[str]:
    result = _run_git(root, ['rev-parse', ref], capture_output=True)
    if not command_ok(result):
        return None
    value = command_stdout(result).strip()
    return value or None
