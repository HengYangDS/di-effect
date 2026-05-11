"""Private pre-push scope helpers and bindings."""

# ============================================================================
# Imports
# ============================================================================

from functools import partial
from pathlib import Path
from typing import Callable
from typing import Optional
from typing import Sequence
from typing import Set
from typing import TextIO
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushScopeRuntimeBindings:
    """Bound pre-push scope helpers for one runtime assembly."""

    read_push_stdin: Callable[[], str]
    collect_push_changed_files: Callable[[Path, str], Optional[Set[str]]]
    requires_ci_template_checks: Callable[[Optional[Set[str]]], bool]
    resolve_template_check_scope_from_payload: Callable[
        [Path, str], Tuple[Optional[Set[str]], bool]
    ]
    resolve_template_check_scope: Callable[[Path], Tuple[Optional[Set[str]], bool]]


@frozen
class _PrePushScopeRuntimeConfig:
    """Static scope-resolution dependencies for one pre-push runtime assembly."""

    stdin: TextIO
    git_executable: Callable[[], str]
    run_capture: Callable[..., Tuple[int, str, str]]
    zero_git_sha: str
    stdin_ref_field_count: int
    scope_paths: Set[str]
    scope_prefixes: Sequence[str]
    stdout: TextIO


@frozen
class _PushRefUpdate:
    """Normalized push-ref update identifiers parsed from one stdin line."""

    local_sha: str
    remote_sha: str


def _build_pre_push_scope_runtime_bindings(
    config: _PrePushScopeRuntimeConfig,
) -> _PrePushScopeRuntimeBindings:
    """Return typed pre-push scope bindings for one runtime assembly."""
    read_push_stdin = partial(_read_push_stdin, stdin=config.stdin)
    collect_push_changed_files = partial(
        _collect_push_changed_files,
        git_executable=config.git_executable,
        run_capture=config.run_capture,
        zero_git_sha=config.zero_git_sha,
        stdin_ref_field_count=config.stdin_ref_field_count,
    )
    requires_ci_template_checks = partial(
        _requires_ci_template_checks,
        scope_paths=set(config.scope_paths),
        scope_prefixes=tuple(config.scope_prefixes),
    )
    resolve_template_check_scope_from_payload = partial(
        _resolve_template_check_scope_from_payload,
        collect_push_changed_files=collect_push_changed_files,
        requires_ci_template_checks=requires_ci_template_checks,
        stdout=config.stdout,
    )
    return _PrePushScopeRuntimeBindings(
        read_push_stdin=read_push_stdin,
        collect_push_changed_files=collect_push_changed_files,
        requires_ci_template_checks=requires_ci_template_checks,
        resolve_template_check_scope_from_payload=resolve_template_check_scope_from_payload,
        resolve_template_check_scope=partial(
            _resolve_template_check_scope,
            read_push_stdin=read_push_stdin,
            resolve_template_check_scope_from_payload=resolve_template_check_scope_from_payload,
        ),
    )


def _run_capture_stdout(
    root: Path,
    command: Sequence[str],
    *,
    run_capture: Callable[..., Tuple[int, str, str]],
) -> Optional[str]:
    """Run one capture command and return stdout on success."""
    code, stdout, _stderr = run_capture(list(command), cwd=root)
    if code != 0:
        return None
    return str(stdout or '')


def _normalize_changed_paths(stdout: str) -> Set[str]:
    """Return normalized changed paths from one git name-only payload."""
    changed: Set[str] = set()
    for rel in stdout.splitlines():
        token = rel.strip().replace('\\', '/')
        if token:
            changed.add(token)
    return changed


def _collect_diff_names(
    root: Path,
    revision_range: str,
    *,
    git_executable: Callable[[], str],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> Optional[Set[str]]:
    """Return changed file names for one revision range."""
    stdout = _run_capture_stdout(
        root,
        [git_executable(), 'diff', '--name-only', revision_range],
        run_capture=run_capture,
    )
    if stdout is None:
        return None
    return _normalize_changed_paths(stdout)


def _resolve_remote_default_head(
    root: Path,
    *,
    git_executable: Callable[[], str],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> Optional[str]:
    """Return the symbolic remote default head ref when available."""
    stdout = _run_capture_stdout(
        root,
        [git_executable(), 'symbolic-ref', 'refs/remotes/origin/HEAD'],
        run_capture=run_capture,
    )
    if stdout is None:
        return None
    ref = stdout.strip()
    return ref or None


def _merge_base_commands(
    default_ref: str,
    local_sha: str,
    *,
    git_executable: Callable[[], str],
) -> Tuple[Tuple[str, ...], ...]:
    """Return canonical merge-base probe commands for one new-branch push."""
    return (
        (git_executable(), 'merge-base', '--fork-point', default_ref, local_sha),
        (git_executable(), 'merge-base', default_ref, local_sha),
    )


def _resolve_merge_base(
    root: Path,
    *,
    default_ref: str,
    local_sha: str,
    git_executable: Callable[[], str],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> Optional[str]:
    """Resolve the first available merge-base for one new-branch push."""
    for command in _merge_base_commands(
        default_ref,
        local_sha,
        git_executable=git_executable,
    ):
        stdout = _run_capture_stdout(
            root,
            command,
            run_capture=run_capture,
        )
        token = str(stdout or '').strip()
        if token:
            return token
    return None


def _resolve_new_branch_changed_files(
    root: Path,
    local_sha: str,
    *,
    git_executable: Callable[[], str],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> Optional[Set[str]]:
    """Derive changed files for a new-branch push using the remote default merge-base."""
    default_ref = _resolve_remote_default_head(
        root,
        git_executable=git_executable,
        run_capture=run_capture,
    )
    if not default_ref:
        return None
    merge_base = _resolve_merge_base(
        root,
        default_ref=default_ref,
        local_sha=local_sha,
        git_executable=git_executable,
        run_capture=run_capture,
    )
    if not merge_base:
        return None
    return _collect_diff_names(
        root,
        f'{merge_base}..{local_sha}',
        git_executable=git_executable,
        run_capture=run_capture,
    )


def _parse_push_ref_update(
    line: str,
    *,
    stdin_ref_field_count: int,
) -> Optional[_PushRefUpdate]:
    """Parse one non-empty push-stdin line into normalized revision identifiers."""
    parts = line.split()
    if len(parts) < stdin_ref_field_count:
        return None
    return _PushRefUpdate(
        local_sha=parts[1].strip(),
        remote_sha=parts[3].strip(),
    )


def _resolve_push_ref_changed_files(
    root: Path,
    ref_update: _PushRefUpdate,
    *,
    git_executable: Callable[[], str],
    run_capture: Callable[..., Tuple[int, str, str]],
    zero_git_sha: str,
) -> Optional[Set[str]]:
    """Resolve changed files for one parsed push-ref update."""
    if ref_update.local_sha == zero_git_sha:
        return set()
    if ref_update.remote_sha == zero_git_sha:
        return _resolve_new_branch_changed_files(
            root,
            ref_update.local_sha,
            git_executable=git_executable,
            run_capture=run_capture,
        )
    return _collect_diff_names(
        root,
        f'{ref_update.remote_sha}..{ref_update.local_sha}',
        git_executable=git_executable,
        run_capture=run_capture,
    )


def _collect_push_changed_files(
    root: Path,
    stdin_payload: str,
    *,
    git_executable: Callable[[], str],
    run_capture: Callable[..., Tuple[int, str, str]],
    zero_git_sha: str,
    stdin_ref_field_count: int,
) -> Optional[Set[str]]:
    """Collect changed files for refs being pushed; return None when unknown."""
    payload = stdin_payload.strip()
    if not payload:
        return None
    changed: Set[str] = set()
    for raw_line in payload.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        ref_update = _parse_push_ref_update(
            line,
            stdin_ref_field_count=stdin_ref_field_count,
        )
        if ref_update is None:
            return None
        derived = _resolve_push_ref_changed_files(
            root,
            ref_update,
            git_executable=git_executable,
            run_capture=run_capture,
            zero_git_sha=zero_git_sha,
        )
        if derived is None:
            return None
        changed.update(derived)
    return changed


def _requires_ci_template_checks(
    changed_files: Optional[Set[str]],
    *,
    scope_paths: Set[str],
    scope_prefixes: Sequence[str],
) -> bool:
    """Return whether CI template checks are relevant for one push payload."""
    if changed_files is None:
        return True
    for rel in changed_files:
        if rel in scope_paths:
            return True
        if any(rel.startswith(prefix) for prefix in scope_prefixes):
            return True
    return False


def _read_push_stdin(*, stdin: TextIO) -> str:
    """Read one git pre-push stdin payload and tolerate captured test stdin."""
    try:
        return str(stdin.read() or '')
    except OSError:
        return ''


def _template_check_scope_summary(
    changed_files: Optional[Set[str]],
    *,
    template_checks_required: bool,
) -> str:
    """Return the canonical summary line for one resolved pre-push scope."""
    if changed_files is None:
        return '[pre-push] changed-files scope unavailable; running conservative checks.\n'
    check_state = 'on' if template_checks_required else 'off'
    return f'[pre-push] changed-files={len(changed_files)}; ci-template-check={check_state}\n'


def _resolve_template_check_scope_from_payload(
    root: Path,
    stdin_payload: str,
    *,
    collect_push_changed_files: Callable[[Path, str], Optional[Set[str]]],
    requires_ci_template_checks: Callable[[Optional[Set[str]]], bool],
    stdout: TextIO,
) -> Tuple[Optional[Set[str]], bool]:
    """Resolve push-changed files and template-check relevance from one payload."""
    push_stdin = str(stdin_payload or '')
    changed_files = collect_push_changed_files(root, push_stdin)
    template_checks_required = requires_ci_template_checks(changed_files)
    stdout.write(
        _template_check_scope_summary(
            changed_files,
            template_checks_required=template_checks_required,
        )
    )
    return changed_files, template_checks_required


def _resolve_template_check_scope(
    root: Path,
    *,
    read_push_stdin: Callable[[], str],
    resolve_template_check_scope_from_payload: Callable[
        [Path, str], Tuple[Optional[Set[str]], bool]
    ],
) -> Tuple[Optional[Set[str]], bool]:
    """Resolve push scope by reading stdin only when the caller has no payload yet."""
    return resolve_template_check_scope_from_payload(root, read_push_stdin())
