"""Pre-commit control helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple

from _hook.planning.steps import _HookStep

from _pre_commit.runtime.groups.execution import _build_step_group_runtime
from _pre_commit.runtime.groups.execution import _run_pre_commit_step_groups
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitRuntime:
    """Static runtime surface consumed by pre-commit control orchestration."""

    repo_root: Callable[[], Path]
    monotonic: Callable[[], float]
    stdout: TextIO
    stderr: TextIO
    should_use_host_pre_commit: Callable[[Path], bool]
    force_docker_gates: Callable[[], bool]
    finalize_pre_commit: Callable[..., int]
    staged_files: Callable[[], List[str]]
    check_violations: Callable[[Sequence[str]], Dict[str, List[str]]]
    resolve_pre_commit_config_path: Callable[[Path], Path]
    should_run_root_artifact_check: Callable[[Path], bool]
    build_pre_commit_steps: Callable[..., List[_HookStep]]
    emit_execution_plan: Callable[..., object]
    has_runnable_steps: Callable[..., bool]
    resolve_docker_gate_requirement: Callable[..., bool]
    reap_stale_index_lock: Callable[[Path], bool]
    materialize_resolved_governance_facts: Callable[..., Tuple[Dict[str, object], str]]
    allow_host_gates: Callable[[], bool]
    run_primary_worktree_branch_guard: Callable[..., int]
    run_primary_worktree_mutation_guard: Callable[..., int]
    run_command: Callable[..., Any]
    ensure_docker_gate: Callable[[Path], int]
    git_ops_guard: Callable[..., Any]
    runnable_group_steps: Callable[..., Mapping[str, Sequence[_HookStep]]]
    build_semantic_gate_env: Callable[..., Dict[str, str]]
    run_root_artifact_heal: Callable[..., int]
    run_root_artifact_policy: Callable[..., int]
    run_skill_activation_routing: Callable[..., int]
    run_pre_commit_with_autofix: Callable[..., int]
    docker_gate_service: str
    prepare_docker_shadow: Callable[..., int]
    cleanup_docker_shadow: Callable[..., int]
    git_ops_guard_relative: Path


class _RunState:
    """Mutable state shared across pre-commit orchestration helpers."""

    def __init__(
        self,
        *,
        repo_root: Path,
        host_mode: bool,
        force_docker_mode: bool,
        started_total: float,
    ) -> None:
        self.repo_root = repo_root
        self.host_mode = host_mode
        self.force_docker_mode = force_docker_mode
        self.started_total = started_total
        self.stage_seconds: Dict[str, float] = {
            'docker_gate': 0.0,
            'root_artifact': 0.0,
            'hook_stage': 0.0,
            'total': 0.0,
        }
        self.staged_paths: List[str] = []
        self.governance_manifest_rel_path: Optional[str] = None


def _build_state(*, runtime: _PreCommitRuntime) -> _RunState:
    """Build shared run state from the injected runtime."""
    repo_root = runtime.repo_root()
    return _RunState(
        repo_root=repo_root,
        host_mode=runtime.should_use_host_pre_commit(repo_root),
        force_docker_mode=runtime.force_docker_gates(),
        started_total=runtime.monotonic(),
    )


def _finish(*, runtime: _PreCommitRuntime, state: _RunState, exit_code: int) -> int:
    """Finalize telemetry and return the persisted exit code."""
    state.stage_seconds['total'] = max(0.0, runtime.monotonic() - state.started_total)
    return runtime.finalize_pre_commit(
        repo_root=state.repo_root,
        host_mode=state.host_mode,
        staged_paths=state.staged_paths,
        governance_manifest_rel_path=state.governance_manifest_rel_path,
        stage_seconds=state.stage_seconds,
        exit_code=int(exit_code),
    )


def _fail_violations(
    *,
    runtime: _PreCommitRuntime,
    state: _RunState,
    violations: Dict[str, List[str]],
) -> int:
    """Report staged-file encoding violations and fail the hook."""
    runtime.stderr.write('ERROR: Staged files must be UTF-8 (no BOM) with LF line endings.\n')
    for path, issues in sorted(violations.items()):
        runtime.stderr.write('  {}: {}\n'.format(path, ', '.join(issues)))
    return _finish(runtime=runtime, state=state, exit_code=1)


def _emit_governance_contract_error(
    *,
    runtime: _PreCommitRuntime,
    error: ValueError,
) -> None:
    """Emit one governed changed-scope contract violation payload."""
    runtime.stderr.write(
        'ERROR: Governance facts contract is unresolved for the current staged scope.\n'
    )
    for issue in str(error).splitlines():
        token = str(issue or '').strip()
        if token:
            runtime.stderr.write(f'  {token}\n')


def _prepare_steps(
    *,
    runtime: _PreCommitRuntime,
    state: _RunState,
) -> Tuple[Optional[List[_HookStep]], Optional[int]]:
    """Collect staged inputs and resolve the execution plan."""
    state.staged_paths = runtime.staged_files()
    violations = runtime.check_violations(state.staged_paths)
    if violations:
        return (None, _fail_violations(runtime=runtime, state=state, violations=violations))
    config_exists = runtime.resolve_pre_commit_config_path(state.repo_root).exists()
    root_artifact_required = runtime.should_run_root_artifact_check(state.repo_root)
    steps = runtime.build_pre_commit_steps(
        staged_paths=state.staged_paths,
        config_exists=config_exists,
        root_artifact_required=root_artifact_required,
    )
    runtime.emit_execution_plan('pre-commit', steps, emit=runtime.stdout.write)
    if not runtime.has_runnable_steps(steps):
        runtime.stdout.write(
            '[pre-commit] no runnable groups for current scope; skipping gate startup.\n'
        )
        return (None, _finish(runtime=runtime, state=state, exit_code=0))
    return (steps, None)


def _materialize_scope_manifests(
    *,
    runtime: _PreCommitRuntime,
    state: _RunState,
    resolved_paths: Sequence[str],
) -> Optional[int]:
    """Materialize the authoritative governance manifest for one staged scope."""
    try:
        _, state.governance_manifest_rel_path = runtime.materialize_resolved_governance_facts(
            state.repo_root,
            paths=resolved_paths,
        )
    except ValueError as exc:
        _emit_governance_contract_error(runtime=runtime, error=exc)
        return _finish(runtime=runtime, state=state, exit_code=1)
    return None


def _emit_host_fast_path_notice(
    *,
    runtime: _PreCommitRuntime,
    state: _RunState,
) -> None:
    """Emit the canonical host-fast-path notice when local tooling is selected."""
    if state.host_mode and not runtime.allow_host_gates():
        runtime.stdout.write('[pre-commit] host fast path selected (local toolchain available).\n')


def _run_worktree_guards(
    *,
    runtime: _PreCommitRuntime,
    state: _RunState,
) -> Optional[int]:
    """Run primary-worktree safety guards after manifest materialization."""
    guard_code = runtime.run_primary_worktree_branch_guard(
        repo_root=state.repo_root,
        run_command=runtime.run_command,
    )
    if guard_code != 0:
        return _finish(runtime=runtime, state=state, exit_code=guard_code)
    mutation_guard_code = runtime.run_primary_worktree_mutation_guard(
        repo_root=state.repo_root,
        run_command=runtime.run_command,
    )
    if mutation_guard_code != 0:
        return _finish(runtime=runtime, state=state, exit_code=mutation_guard_code)
    return None


def _prepare_manifest_and_guards(
    *,
    runtime: _PreCommitRuntime,
    state: _RunState,
) -> Optional[int]:
    """Prepare manifests and enforce worktree safety guards."""
    runtime.reap_stale_index_lock(state.repo_root)
    manifest_exit = _materialize_scope_manifests(
        runtime=runtime,
        state=state,
        resolved_paths=tuple(state.staged_paths),
    )
    if manifest_exit is not None:
        return manifest_exit
    _emit_host_fast_path_notice(runtime=runtime, state=state)
    return _run_worktree_guards(runtime=runtime, state=state)


def _needs_docker_gate(
    *,
    runtime: _PreCommitRuntime,
    state: _RunState,
    steps: Sequence[_HookStep],
) -> bool:
    """Return whether the resolved pre-commit plan needs Docker gate startup."""
    if state.force_docker_mode and not state.host_mode:
        return runtime.has_runnable_steps(steps)
    return runtime.resolve_docker_gate_requirement(
        steps,
        host_mode=state.host_mode,
    )


def _start_docker_gate(
    *,
    runtime: _PreCommitRuntime,
    state: _RunState,
) -> Optional[int]:
    """Start Docker gate for one already-resolved pre-commit run when needed."""
    started_gate = runtime.monotonic()
    gate_code = runtime.ensure_docker_gate(state.repo_root)
    state.stage_seconds['docker_gate'] = max(0.0, runtime.monotonic() - started_gate)
    runtime.stdout.write(
        '[pre-commit] docker gate ready in {:.2f}s\n'.format(state.stage_seconds['docker_gate'])
    )
    if gate_code != 0:
        return _finish(runtime=runtime, state=state, exit_code=gate_code)
    return None


def _prepare_runtime_gate(
    *,
    runtime: _PreCommitRuntime,
    state: _RunState,
    steps: Sequence[_HookStep],
) -> Optional[int]:
    """Apply pre-step runtime gating policy and start Docker when required."""
    needs_docker_gate = _needs_docker_gate(runtime=runtime, state=state, steps=steps)
    guard_code = _prepare_manifest_and_guards(runtime=runtime, state=state)
    if guard_code is not None:
        return guard_code
    if state.host_mode or not needs_docker_gate:
        return None
    return _start_docker_gate(runtime=runtime, state=state)


def _run_guarded_steps(
    *,
    runtime: _PreCommitRuntime,
    state: _RunState,
    steps: Sequence[_HookStep],
) -> int:
    """Execute runnable pre-commit step groups within the git-ops guard."""
    try:
        with runtime.git_ops_guard(state.repo_root):
            hook_code = _run_pre_commit_step_groups(
                state.repo_root,
                runnable_steps=runtime.runnable_group_steps(steps),
                host_mode=state.host_mode,
                force_docker_mode=state.force_docker_mode,
                staged_paths=state.staged_paths,
                governance_manifest_rel_path=state.governance_manifest_rel_path,
                stage_seconds=state.stage_seconds,
                runtime=_build_step_group_runtime(runtime),
            )
    except TimeoutError:
        runtime.stderr.write(
            'ERROR: Timed out waiting for git operations guard lock '
            f'({runtime.git_ops_guard_relative.as_posix()}).\n'
        )
        return _finish(runtime=runtime, state=state, exit_code=2)
    final_code = _finish(runtime=runtime, state=state, exit_code=hook_code)
    if hook_code == 0:
        runtime.stdout.write('[pre-commit] total {:.2f}s\n'.format(state.stage_seconds['total']))
    return final_code


def _run_main(*, runtime: _PreCommitRuntime) -> int:
    """Run the pre-commit hook using the assembled local runtime."""
    state = _build_state(runtime=runtime)
    steps, early_exit = _prepare_steps(runtime=runtime, state=state)
    if early_exit is not None:
        return int(early_exit)
    if steps is None:
        return _finish(runtime=runtime, state=state, exit_code=0)
    gate_exit = _prepare_runtime_gate(runtime=runtime, state=state, steps=steps)
    if gate_exit is not None:
        return gate_exit
    return _run_guarded_steps(runtime=runtime, state=state, steps=steps)
