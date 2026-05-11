"""Pre-push branch publication policy helpers and bindings."""

# ============================================================================
# Imports
# ============================================================================

from functools import partial
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Optional
from typing import TextIO
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushPolicyRuntimeBindings:
    """Bound pre-push branch policy helpers for one runtime assembly."""

    normalize_head_branch_name: Callable[[str], str]
    resolve_active_head_branch_name: Callable[[Path], str]
    resolve_push_source_branch: Callable[..., str]
    collect_push_branch_policy_violations: Callable[..., Tuple[str, ...]]
    run_push_branch_policy: Callable[[str], int]


@frozen
class _PrePushPolicyRuntimeConfig:
    """Static branch-publication policy dependencies for one pre-push assembly."""

    load_branch_promotion_policy: Callable[[], Any]
    run_capture: Callable[..., Tuple[int, str, str]]
    git_executable: Callable[[], str]
    repo_root: Callable[[], Path]
    load_branch_promotion_evaluator: Callable[[], Any]
    zero_git_sha: str
    stdin_ref_field_count: int
    branch_policy_bypassed: Callable[[], bool]
    branch_policy_bypass_hint: str
    streams: Tuple[TextIO, TextIO]


def _build_pre_push_policy_runtime_bindings(
    config: _PrePushPolicyRuntimeConfig,
) -> _PrePushPolicyRuntimeBindings:
    """Return typed pre-push branch policy bindings for one runtime assembly."""
    stdout, stderr = config.streams
    normalize_head_branch_name = partial(
        _normalize_head_branch_name,
        load_branch_promotion_policy=config.load_branch_promotion_policy,
    )
    resolve_active_head_branch_name = partial(
        _resolve_active_head_branch_name,
        run_capture=config.run_capture,
        git_executable=config.git_executable,
        normalize_head_branch_name=normalize_head_branch_name,
    )
    resolve_push_source_branch = partial(
        _resolve_push_source_branch,
        resolve_active_head_branch_name=resolve_active_head_branch_name,
        normalize_head_branch_name=normalize_head_branch_name,
    )
    collect_push_branch_policy_violations = partial(
        _collect_push_branch_policy_violations,
        root=None,
        repo_root=config.repo_root,
        load_branch_promotion_evaluator=config.load_branch_promotion_evaluator,
        resolve_push_source_branch=resolve_push_source_branch,
        normalize_head_branch_name=normalize_head_branch_name,
        zero_git_sha=config.zero_git_sha,
        stdin_ref_field_count=config.stdin_ref_field_count,
        branch_policy_bypass=config.branch_policy_bypass_hint,
    )
    return _PrePushPolicyRuntimeBindings(
        normalize_head_branch_name=normalize_head_branch_name,
        resolve_active_head_branch_name=resolve_active_head_branch_name,
        resolve_push_source_branch=resolve_push_source_branch,
        collect_push_branch_policy_violations=collect_push_branch_policy_violations,
        run_push_branch_policy=partial(
            _run_push_branch_policy,
            collect_push_branch_policy_violations=collect_push_branch_policy_violations,
            branch_policy_bypassed=config.branch_policy_bypassed,
            branch_policy_bypass_hint=config.branch_policy_bypass_hint,
            stdout=stdout,
            stderr=stderr,
        ),
    )


def _normalize_head_branch_name(
    ref: str,
    *,
    load_branch_promotion_policy: Callable[[], Any],
) -> str:
    """Return one normalized branch token for one ref-like value."""
    policy = load_branch_promotion_policy()
    token = str(policy.normalize_branch_name(str(ref or '').strip()))
    return token.strip()


def _resolve_active_head_branch_name(
    root: Path,
    *,
    run_capture: Callable[..., Tuple[int, str, str]],
    git_executable: Callable[[], str],
    normalize_head_branch_name: Callable[[str], str],
) -> str:
    """Resolve the current local branch name when a push payload uses ``HEAD``."""
    code, stdout, _stderr = run_capture(
        [git_executable(), 'symbolic-ref', '--quiet', '--short', 'HEAD'],
        cwd=root,
    )
    if code != 0:
        return ''
    return normalize_head_branch_name(stdout)


def _resolve_push_source_branch(
    local_ref: str,
    *,
    root: Path,
    resolve_active_head_branch_name: Callable[..., str],
    normalize_head_branch_name: Callable[[str], str],
) -> str:
    """Return one normalized local source branch, resolving ``HEAD`` when needed."""
    branch = normalize_head_branch_name(local_ref)
    if branch and branch != 'HEAD':
        return branch
    head_branch = resolve_active_head_branch_name(root)
    return head_branch or branch


def _collect_push_branch_policy_violations(
    stdin_payload: str,
    *,
    root: Optional[Path],
    repo_root: Callable[[], Path],
    load_branch_promotion_evaluator: Callable[[], Any],
    resolve_push_source_branch: Callable[..., str],
    normalize_head_branch_name: Callable[[str], str],
    zero_git_sha: str,
    stdin_ref_field_count: int,
    branch_policy_bypass: str,
) -> Tuple[str, ...]:
    """Return branch publication violations for one push payload."""
    payload = str(stdin_payload or '').strip()
    if not payload:
        return ()
    evaluator = load_branch_promotion_evaluator()
    root_path = root if root is not None else repo_root()
    violations = []
    for raw_line in payload.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < stdin_ref_field_count:
            violations.append('Unable to parse pushed refs from pre-push payload.')
            continue
        local_ref, local_sha, remote_ref, _remote_sha = parts[:stdin_ref_field_count]
        if local_sha == zero_git_sha:
            continue
        local_branch = resolve_push_source_branch(local_ref, root=root_path)
        remote_branch = normalize_head_branch_name(remote_ref)
        violations.extend(
            evaluator.collect_push_publication_violations(
                local_branch=local_branch,
                remote_branch=remote_branch,
                branch_policy_bypass=branch_policy_bypass,
            )
        )
    return tuple(violations)


def _run_push_branch_policy(
    stdin_payload: str,
    *,
    collect_push_branch_policy_violations: Callable[[str], Tuple[str, ...]],
    branch_policy_bypassed: Callable[[], bool],
    branch_policy_bypass_hint: str,
    stdout: TextIO,
    stderr: TextIO,
) -> int:
    """Validate branch publication policy for the active push payload."""
    violations = collect_push_branch_policy_violations(stdin_payload)
    if not violations:
        return 0
    if branch_policy_bypassed():
        stdout.write(
            f'[pre-push] branch publication bypass active via {branch_policy_bypass_hint}.\n'
        )
        return 0
    stderr.writelines(f'ERROR: {violation}\n' for violation in violations)
    return 2
