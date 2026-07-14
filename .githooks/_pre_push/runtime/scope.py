"""Private pre-push scope planning helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from _hook.planning.steps import _HookStep
from attrs import frozen

from _pre_push.runtime.state import _finish
from _pre_push.runtime.state import _RunState

# ============================================================================
# Types and Constants
# ============================================================================

_FULL_POLICY_TRIGGER_PATHS = {
    '.pre-commit-config.yaml',
    '.pre-commit-fast.yaml',
    'AGENTS.md',
    'docs/_meta/agent_manifest.json',
    'docs/_meta/agent_directives/command_plane_convergence.json',
    'rules/lint/module_layout.schema.json',
    '.config/tooling/repo/exception_budget.toml',
    '.config/tooling/repo/execution_boundary.toml',
    '.config/tooling/repo/import_boundary_contracts.toml',
    '.config/tooling/repo/package_init_boundaries.toml',
    '.config/tooling/repo/package_metadata.toml',
    '.config/tooling/repo/public_api_registry.toml',
    '.config/tooling/repo/public_import_contracts.toml',
    'packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json',
}
_FULL_POLICY_TRIGGER_PREFIXES = (
    '.githooks/',
    'rules/agents/',
    'skills/',
    'packages/di-effect-tooling/src/di_effect_tooling/docs/quality/strict/',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/',
)

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ScopePlanResolution:
    """Resolved scope, shared env, and early-exit state for pre-push orchestration."""

    shared_env: dict[str, str] | None
    plan_steps: list[_HookStep] | None
    early_exit: int | None


def _early_scope_plan(early_exit: int) -> _ScopePlanResolution:
    """Return an early-exit scope-plan payload."""
    return _ScopePlanResolution(
        shared_env=None,
        plan_steps=None,
        early_exit=int(early_exit),
    )


def _resolve_push_stdin(
    *,
    runtime: object,
    state: _RunState,
) -> tuple[str | None, int | None]:
    """Run pre-push guards and branch policy before resolving changed scope."""
    guard_code = runtime.run_primary_worktree_guard(state.root)
    if guard_code != 0:
        return (None, _finish(runtime=runtime, state=state, exit_code=guard_code))
    runtime.reap_stale_index_lock(state.root)
    push_stdin = runtime.read_push_stdin()
    push_policy_code = runtime.run_push_branch_policy(push_stdin)
    if push_policy_code != 0:
        return (None, _finish(runtime=runtime, state=state, exit_code=push_policy_code))
    return (push_stdin, None)


def _resolve_changed_scope(
    *,
    runtime: object,
    state: _RunState,
    push_stdin: str,
) -> None:
    """Resolve changed files and template-check requirement for the active push."""
    if push_stdin:
        state.changed_files, state.template_checks_required = (
            runtime.resolve_template_check_scope_from_payload(
                state.root,
                push_stdin,
            )
        )
        state.governance_files = runtime.collect_push_governance_files(
            state.root,
            push_stdin,
        )
        state.full_policy_required = _requires_full_policy_scan(state.changed_files)
        return
    state.changed_files, state.template_checks_required = runtime.resolve_template_check_scope(
        state.root
    )
    state.governance_files = state.changed_files
    state.full_policy_required = _requires_full_policy_scan(state.changed_files)


def _requires_full_policy_scan(changed_files: Sequence[str] | None) -> bool:
    """Return whether one push scope touches global governance policy surfaces."""
    if changed_files is None:
        return True
    for raw_path in changed_files:
        rel_path = str(raw_path or '').strip().replace('\\', '/')
        if rel_path in _FULL_POLICY_TRIGGER_PATHS:
            return True
        if any(rel_path.startswith(prefix) for prefix in _FULL_POLICY_TRIGGER_PREFIXES):
            return True
    return False


def _resolved_scope_paths(*, state: _RunState) -> tuple[str, ...]:
    """Return resolved changed-scope paths in stable tuple form."""
    return () if state.changed_files is None else tuple(state.changed_files)


def _resolved_governance_scope_paths(*, state: _RunState) -> tuple[str, ...]:
    """Return the target-side changed paths used by governance facts."""
    return () if state.governance_files is None else tuple(state.governance_files)


def _emit_governance_contract_error(*, runtime: object, error: ValueError) -> None:
    """Emit one governed changed-scope contract violation payload."""
    runtime.stderr.write(
        'ERROR: Governance facts contract is unresolved for the current push scope.\n'
    )
    for issue in str(error).splitlines():
        token = str(issue or '').strip()
        if token:
            runtime.stderr.write(f'  {token}\n')


def _materialize_scope_manifest(
    *,
    runtime: object,
    state: _RunState,
    resolved_paths: Sequence[str],
) -> int | None:
    """Materialize the authoritative governance manifest for one resolved push scope."""
    if state.changed_files is not None and state.governance_files is None:
        runtime.stderr.write(
            'ERROR: Target-side governance scope is unavailable for the current push.\n'
        )
        return _finish(runtime=runtime, state=state, exit_code=1)
    try:
        _, state.governance_manifest_rel_path = runtime.materialize_resolved_governance_facts(
            state.root,
            paths=resolved_paths,
        )
    except ValueError as error:
        _emit_governance_contract_error(runtime=runtime, error=error)
        return _finish(runtime=runtime, state=state, exit_code=1)
    return None


def _build_initial_plan(
    *,
    runtime: object,
    state: _RunState,
) -> tuple[dict[str, str], list[_HookStep]]:
    """Build the initial pre-push shared env and plan."""
    shared_env = runtime.build_shared_env(
        state.root,
        governance_manifest_rel_path=state.governance_manifest_rel_path,
    )
    return (
        shared_env,
        runtime.build_pre_push_steps(
            strict_mode=state.strict_mode,
            run_hardening=state.run_hardening,
            template_checks_required=state.template_checks_required,
            full_policy_required=state.full_policy_required,
            governance_manifest_rel_path=state.governance_manifest_rel_path,
        ),
    )


def _resolve_scope_plan(
    *,
    runtime: object,
    state: _RunState,
) -> _ScopePlanResolution:
    """Return the initial execution plan for one already-resolved push scope."""
    shared_env, plan_steps = _build_initial_plan(runtime=runtime, state=state)
    runtime.emit_execution_plan('pre-push', plan_steps, emit=runtime.stdout.write)
    if runtime.has_runnable_steps(plan_steps):
        return _ScopePlanResolution(
            shared_env=shared_env,
            plan_steps=plan_steps,
            early_exit=None,
        )
    runtime.stdout.write(
        '[pre-push] no runnable step groups for current scope; skipping gate startup.\n'
    )
    return _early_scope_plan(_finish(runtime=runtime, state=state, exit_code=0))


def _resolve_scope_and_plan(
    *,
    runtime: object,
    state: _RunState,
) -> _ScopePlanResolution:
    """Resolve push scope, manifest, and initial execution plan."""
    push_stdin, early_exit = _resolve_push_stdin(runtime=runtime, state=state)
    if early_exit is not None:
        return _early_scope_plan(early_exit)
    _resolve_changed_scope(
        runtime=runtime,
        state=state,
        push_stdin=str(push_stdin or ''),
    )
    manifest_exit = _materialize_scope_manifest(
        runtime=runtime,
        state=state,
        resolved_paths=_resolved_governance_scope_paths(state=state),
    )
    if manifest_exit is not None:
        return _early_scope_plan(manifest_exit)
    return _resolve_scope_plan(runtime=runtime, state=state)
