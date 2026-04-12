"""Run an agentic workflow with guardrailed automation defaults."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_json_document
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.repo.agent_guide_contract_policy import AGENT_GUIDE_REQUIRED_READING
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.chronicle_runtime import event_status as chronicle_event_status
from di_effect_tooling.repo.chronicle_runtime import event_task_id as chronicle_event_task_id
from di_effect_tooling.repo.chronicle_runtime import event_timestamp as chronicle_event_timestamp
from di_effect_tooling.repo.chronicle_runtime import event_type as chronicle_event_type
from di_effect_tooling.repo.chronicle_runtime import load_transition_chronicle_rows
from di_effect_tooling.repo.chronicle_runtime import resolve_shared_chronicle_file
from di_effect_tooling.repo.opportunity_defaults import refactor_opportunity_tasks_runtime_json
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.repo.work_tracking_defaults import work_tracking_state_mirror_runtime_json
from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status
from di_effect_tooling.work_tracking.provider import resolve_work_provider_status
from di_effect_tooling.workflow.coercion import parse_utc_timestamp
from di_effect_tooling.workflow.control_plane_task_worktree import _build_agents_command
from di_effect_tooling.workflow.control_plane_task_worktree import _git_has_changes  # noqa: F401
from di_effect_tooling.workflow.control_plane_task_worktree import _has_any_tasks  # noqa: F401
from di_effect_tooling.workflow.control_plane_task_worktree import (
    _maybe_bootstrap_task,  # noqa: F401
)
from di_effect_tooling.workflow.control_plane_task_worktree import (  # noqa: F401
    _resolve_control_plane_task_branch,
)
from di_effect_tooling.workflow.control_plane_task_worktree import _resolve_runtime_execution_root
from di_effect_tooling.workflow.control_plane_task_worktree import _runtime_capabilities
from di_effect_tooling.workflow.control_plane_task_worktree import _safe_id
from di_effect_tooling.workflow.control_plane_task_worktree import (
    _select_control_plane_task_id,  # noqa: F401
)
from di_effect_tooling.workflow.control_plane_task_worktree import _utc_stamp
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.runtime_provider import (
    resolve_runtime_provider as resolve_runtime_provider_shared,
)
from di_effect_tooling.workflow.steps import run_labeled_steps_with_records

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

PROFILE_DEFAULTS: Dict[str, Dict[str, object]] = {
    'quick': {
        'policy_mode': 'fast',
        'test_mode': 'none',
        'docs_mode': 'none',
    },
    'standard': {
        'policy_mode': 'fast',
        'test_mode': 'changed-fast',
        'docs_mode': 'fast',
    },
    'hardening': {
        'policy_mode': 'full',
        'test_mode': 'full',
        'docs_mode': 'full',
    },
}

_POLICY_MODES = {'none', 'fast', 'changed', 'full'}
_TEST_MODES = {'none', 'changed-fast', 'changed', 'fast', 'full'}
_DOCS_MODES = {'none', 'fast', 'full'}
_POLICY_PROFILE_MAP = {
    'quick': 'interactive',
    'standard': 'supervised',
    'hardening': 'unattended',
}

_DEFAULTS = SimpleNamespace(
    profile='standard',
    policy_mode=None,
    test_mode=None,
    docs_mode=None,
    agent_id=None,
    agents_dir=None,
    autopilot_cycles=1,
    autopilot_interval=5,
    autopilot_sync_files=True,
    bootstrap_task_from_git=True,
    bootstrap_task_prefix='auto-agentic',
    bootstrap_task_title='Autogenerated agentic task',
    bootstrap_scope='agentic',
    bootstrap_type='chore',
    bootstrap_priority=2,
    commit_plan=True,
    commit_execute=False,
    commit_push=False,
    git_config='',
    work_provider=None,
    runtime_provider=None,
    require_work_provider_ready=True,
    enforce_single_master_lock=True,
    allow_adapter_work_provider=False,
    mcp_profile=None,
    enforce_mcp_gates=True,
    mcp_gate_strict=True,
    continue_on_failure=False,
    verbose_output=False,
    evidence_dir=None,
    evidence_tag=None,
)

RuntimeInitBuilder = Callable[[], Dict[str, object]]
RuntimeExecutionBuilder = Callable[[SimpleNamespace, str], List[Dict[str, object]]]
RuntimeCommitBuilder = Callable[[bool, str, str, bool], List[str]]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run provider-adapter agentic workflow automation.',
    add_completion=False,
)

# Helpers


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    profile: str = typer.Option(
        _DEFAULTS.profile,
        '--profile',
        help='Execution profile: quick, standard, or hardening.',
    ),
    policy_mode: Optional[str] = typer.Option(
        _DEFAULTS.policy_mode,
        '--policy-mode',
        help='Policy mode override: none, fast, changed, full.',
    ),
    test_mode: Optional[str] = typer.Option(
        _DEFAULTS.test_mode,
        '--test-mode',
        help='Test mode override: none, changed-fast, changed, fast, full.',
    ),
    docs_mode: Optional[str] = typer.Option(
        _DEFAULTS.docs_mode,
        '--docs-mode',
        help='Docs mode override: none, fast, full.',
    ),
    agent_id: Optional[str] = typer.Option(
        _DEFAULTS.agent_id,
        '--agent-id',
        help='Agent id override (fallback: AGENT_ID env).',
    ),
    agents_dir: Optional[str] = typer.Option(
        _DEFAULTS.agents_dir,
        '--agents-dir',
        help='Runtime state root override (fallback: AGENTS_DIR env).',
    ),
    autopilot_cycles: int = typer.Option(
        _DEFAULTS.autopilot_cycles,
        '--autopilot-cycles',
        help='Autopilot max cycles per run.',
    ),
    autopilot_interval: int = typer.Option(
        _DEFAULTS.autopilot_interval,
        '--autopilot-interval',
        help='Autopilot interval in seconds.',
    ),
    autopilot_sync_files: bool = typer.Option(
        _DEFAULTS.autopilot_sync_files,
        '--autopilot-sync-files/--no-autopilot-sync-files',
        help='Enable or disable autopilot file sync from git status.',
    ),
    bootstrap_task_from_git: bool = typer.Option(
        _DEFAULTS.bootstrap_task_from_git,
        '--bootstrap-task-from-git/--no-bootstrap-task-from-git',
        help='Create a task from git changes when runtime has no task candidate.',
    ),
    bootstrap_task_prefix: str = typer.Option(
        _DEFAULTS.bootstrap_task_prefix,
        '--bootstrap-task-prefix',
        help='Prefix for auto-created task IDs.',
    ),
    bootstrap_task_title: str = typer.Option(
        _DEFAULTS.bootstrap_task_title,
        '--bootstrap-task-title',
        help='Title for auto-created task.',
    ),
    bootstrap_scope: str = typer.Option(
        _DEFAULTS.bootstrap_scope,
        '--bootstrap-scope',
        help='Scope for auto-created task.',
    ),
    bootstrap_type: str = typer.Option(
        _DEFAULTS.bootstrap_type,
        '--bootstrap-type',
        help='Commit type for auto-created task.',
    ),
    bootstrap_priority: int = typer.Option(
        _DEFAULTS.bootstrap_priority,
        '--bootstrap-priority',
        help='Priority for auto-created task (0..5).',
    ),
    commit_plan: bool = typer.Option(
        _DEFAULTS.commit_plan,
        '--commit-plan/--no-commit-plan',
        help='Run runtime commit plan at the end of the workflow.',
    ),
    commit_execute: bool = typer.Option(
        _DEFAULTS.commit_execute,
        '--commit-execute/--no-commit-execute',
        help='Execute runtime commit at the end of the workflow.',
    ),
    commit_push: bool = typer.Option(
        _DEFAULTS.commit_push,
        '--commit-push/--no-commit-push',
        help='Push during commit execution (effective with --commit-execute).',
    ),
    git_config: str = typer.Option(
        _DEFAULTS.git_config,
        '--git-config',
        help='Runtime git config override path (provider-specific).',
    ),
    work_provider: Optional[str] = typer.Option(
        _DEFAULTS.work_provider,
        '--work-provider',
        help='Work-tracking provider override (gitlab, youtrack, control_plane).',
    ),
    runtime_provider: Optional[str] = typer.Option(
        _DEFAULTS.runtime_provider,
        '--runtime-provider',
        help='Optional runtime executor override (supports: control_plane, gitlab, youtrack, noop).',
    ),
    require_work_provider_ready: bool = typer.Option(
        _DEFAULTS.require_work_provider_ready,
        '--require-work-provider-ready/--allow-work-provider-unready',
        help='Require provider environment readiness in workflow preflight.',
    ),
    enforce_single_master_lock: bool = typer.Option(
        _DEFAULTS.enforce_single_master_lock,
        '--enforce-single-master-lock/--allow-non-master-provider',
        help='Enforce single-master control-plane lock for workflow provider.',
    ),
    allow_adapter_work_provider: bool = typer.Option(
        _DEFAULTS.allow_adapter_work_provider,
        '--allow-adapter-work-provider/--disallow-adapter-work-provider',
        help='Allow adapter-only work providers for non-authoritative workflow modes.',
    ),
    mcp_profile: Optional[str] = typer.Option(
        _DEFAULTS.mcp_profile,
        '--mcp-profile',
        help=(
            'MCP gate profile (required; configure explicitly via CLI/config). '
            'See `di_effect_tooling.mcp validate-assembly --json`.'
        ),
    ),
    enforce_mcp_gates: bool = typer.Option(
        _DEFAULTS.enforce_mcp_gates,
        '--enforce-mcp-gates/--no-enforce-mcp-gates',
        help='Run MCP stage gates (plan/edit/validate/release) as required workflow steps.',
    ),
    mcp_gate_strict: bool = typer.Option(
        _DEFAULTS.mcp_gate_strict,
        '--mcp-gate-strict/--mcp-gate-basic',
        help='Use strict endpoint checks for MCP stage gates.',
    ),
    continue_on_failure: bool = typer.Option(
        _DEFAULTS.continue_on_failure,
        '--continue-on-failure/--stop-on-failure',
        help='Continue after required step failures.',
    ),
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose progress output.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        profile=profile,
        policy_mode=policy_mode,
        test_mode=test_mode,
        docs_mode=docs_mode,
        agent_id=agent_id,
        agents_dir=agents_dir,
        autopilot_cycles=autopilot_cycles,
        autopilot_interval=autopilot_interval,
        autopilot_sync_files=autopilot_sync_files,
        bootstrap_task_from_git=bootstrap_task_from_git,
        bootstrap_task_prefix=bootstrap_task_prefix,
        bootstrap_task_title=bootstrap_task_title,
        bootstrap_scope=bootstrap_scope,
        bootstrap_type=bootstrap_type,
        bootstrap_priority=bootstrap_priority,
        commit_plan=commit_plan,
        commit_execute=commit_execute,
        commit_push=commit_push,
        git_config=git_config,
        work_provider=work_provider,
        runtime_provider=runtime_provider,
        require_work_provider_ready=require_work_provider_ready,
        enforce_single_master_lock=enforce_single_master_lock,
        allow_adapter_work_provider=allow_adapter_work_provider,
        mcp_profile=mcp_profile,
        enforce_mcp_gates=enforce_mcp_gates,
        mcp_gate_strict=mcp_gate_strict,
        continue_on_failure=continue_on_failure,
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute the agentic workflow."""
    validate_evidence_options(args.evidence_dir, args.evidence_tag)

    policy_mode, test_mode, docs_mode = _resolve_modes(args)
    root = repo_root()
    env = dict(apply_pythonpath(root=root))
    workflow_id = _safe_id(args.evidence_tag or _utc_stamp())
    trace_id = _safe_id('agentic-{0}'.format(workflow_id))
    policy_profile = _resolve_policy_profile(args.profile)
    mcp_profile_value = _resolve_mcp_profile(args.mcp_profile, root=root)
    work_provider_status = _resolve_work_provider(
        args.work_provider,
        mcp_profile=mcp_profile_value,
        root=root,
    )
    work_provider_lock = resolve_control_plane_lock_status(
        args.work_provider,
        allow_adapter_mode=bool(args.allow_adapter_work_provider),
        enforce_single_master=bool(args.enforce_single_master_lock),
    )
    work_provider_value = str(work_provider_status['provider'])
    try:
        runtime = _resolve_runtime_provider(
            work_provider_value,
            runtime_provider=args.runtime_provider,
        )
    except ConfigError as exc:
        raise typer.BadParameter(str(exc)) from exc
    runtime_provider = str(runtime['runtime_provider'])
    evidence_tag_value = _safe_id(args.evidence_tag or workflow_id)
    _export_workflow_context_env(
        env=env,
        trace_id=trace_id,
        policy_profile=policy_profile,
        evidence_tag=evidence_tag_value,
        mcp_profile=mcp_profile_value,
        work_provider=work_provider_value,
        runtime_provider=runtime_provider,
    )
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='agentic-workflow.log',
        metadata={
            'tool': 'run_agentic_workflow',
            'profile': args.profile,
            'policy_mode': policy_mode,
            'test_mode': test_mode,
            'docs_mode': docs_mode,
            'agents_dir': args.agents_dir or '',
            'trace_id': trace_id,
            'policy_profile': policy_profile,
            'mcp_profile': mcp_profile_value,
            'work_provider': work_provider_value,
            'runtime_provider': runtime_provider,
            'runtime_provider_native': bool(runtime.get('native')),
            'runtime_provider_strategy': str(runtime.get('strategy') or ''),
            'runtime_provider_forced_override': bool(runtime.get('forced_override')),
            'work_provider_ready': bool(work_provider_status.get('ready')),
            'work_provider_single_master': str(
                work_provider_lock.get('single_master_provider', '')
            ),
            'work_provider_authoritative': bool(work_provider_lock.get('authoritative_provider')),
            'work_provider_control_plane_locked': bool(
                work_provider_lock.get('control_plane_locked')
            ),
            'work_provider_allowed_in_current_mode': bool(
                work_provider_lock.get('allowed_in_current_mode')
            ),
            'work_provider_lock_violations': list(work_provider_lock.get('violations') or []),
            'enforce_mcp_gates': bool(args.enforce_mcp_gates),
            'mcp_gate_strict': bool(args.mcp_gate_strict),
            'require_work_provider_ready': bool(args.require_work_provider_ready),
            'enforce_single_master_lock': bool(args.enforce_single_master_lock),
            'allow_adapter_work_provider': bool(args.allow_adapter_work_provider),
            'evidence_tag': evidence_tag_value,
            'workflow_id': workflow_id,
        },
    )
    agent = _resolve_agent_id(args, evidence)
    env['AGENT_ID'] = agent
    if args.agents_dir:
        env['AGENTS_DIR'] = args.agents_dir

    execute = make_evidence_execute(evidence)
    step_results: List[Dict[str, object]] = []
    exit_code = 0
    summary_path: Optional[Path] = None
    weekly_metrics_path: Optional[Path] = None
    started_at = _utc_now()

    if args.verbose_output:
        evidence.emit(f'profile={args.profile}')
        evidence.emit(f'agent_id={agent}')
        evidence.emit(f'workflow_id={workflow_id}')
        evidence.emit(f'trace_id={trace_id}')
        evidence.emit(f'policy_profile={policy_profile}')
        evidence.emit(f'mcp_profile={mcp_profile_value}')
        evidence.emit(f'work_provider={work_provider_value}')
        evidence.emit(f'runtime_provider={runtime_provider}')
        evidence.emit('runtime_provider_native={0}'.format(bool(runtime.get('native'))))
        evidence.emit(
            'runtime_provider_forced_override={0}'.format(bool(runtime.get('forced_override')))
        )
        evidence.emit('work_provider_ready={0}'.format(work_provider_status.get('ready')))
        evidence.emit(
            'work_provider_control_plane_locked={0}'.format(
                work_provider_lock.get('control_plane_locked')
            )
        )
        evidence.emit(
            'work_provider_allowed_in_current_mode={0}'.format(
                work_provider_lock.get('allowed_in_current_mode')
            )
        )
        lock_violations = work_provider_lock.get('violations')
        if isinstance(lock_violations, list) and lock_violations:
            evidence.emit(
                'work_provider_lock_violations={0}'.format(
                    '; '.join(str(item) for item in lock_violations)
                )
            )
        evidence.emit('enforce_single_master_lock={0}'.format(args.enforce_single_master_lock))
        evidence.emit('allow_adapter_work_provider={0}'.format(args.allow_adapter_work_provider))
        evidence.emit(f'enforce_mcp_gates={args.enforce_mcp_gates}')
        evidence.emit(f'mcp_gate_strict={args.mcp_gate_strict}')
        evidence.emit(f'evidence_tag={evidence_tag_value}')

    try:
        init_step = _build_runtime_init_step(runtime_provider=runtime_provider)
        exit_code = _run_steps(
            [init_step],
            root=root,
            env=env,
            execute=execute,
            evidence=evidence,
            results=step_results,
            continue_on_failure=args.continue_on_failure,
        )
        if exit_code != 0 and not args.continue_on_failure:
            return exit_code

        try:
            root = _resolve_runtime_execution_root(
                args,
                root=root,
                env=env,
                evidence=evidence,
                runtime_provider=runtime_provider,
            )
        except RuntimeError as exc:
            evidence.emit(str(exc))
            exit_code = 1
            return 1
        env = _build_execution_env(
            root=root,
            args=args,
            agent_id=agent,
            trace_id=trace_id,
            policy_profile=policy_profile,
            evidence_tag=evidence_tag_value,
            mcp_profile=mcp_profile_value,
            work_provider=work_provider_value,
            runtime_provider=runtime_provider,
        )

        steps = _build_steps(
            args,
            policy_mode=policy_mode,
            test_mode=test_mode,
            docs_mode=docs_mode,
            workflow_id=workflow_id,
            runtime_provider=runtime_provider,
            mcp_profile=mcp_profile_value,
            work_provider=work_provider_value,
            require_work_provider_ready=bool(args.require_work_provider_ready),
            enforce_single_master_lock=bool(args.enforce_single_master_lock),
            allow_adapter_work_provider=bool(args.allow_adapter_work_provider),
            enforce_mcp_gates=bool(args.enforce_mcp_gates),
            mcp_gate_strict=bool(args.mcp_gate_strict),
        )
        run_code = _run_steps(
            steps,
            root=root,
            env=env,
            execute=execute,
            evidence=evidence,
            results=step_results,
            continue_on_failure=args.continue_on_failure,
        )
        if exit_code == 0:
            exit_code = run_code

        finished_at = _utc_now()
        weekly_metrics_path = _write_weekly_metrics(
            evidence=evidence,
            root=root,
            env=env,
            started_at=started_at,
            finished_at=finished_at,
            step_results=step_results,
            trace_id=trace_id,
            workflow_id=workflow_id,
            policy_profile=policy_profile,
            runtime_provider=runtime_provider,
        )
        summary_path = _write_summary(
            evidence=evidence,
            started_at=started_at,
            finished_at=finished_at,
            agent_id=agent,
            profile=args.profile,
            policy_mode=policy_mode,
            test_mode=test_mode,
            docs_mode=docs_mode,
            workflow_id=workflow_id,
            trace_id=trace_id,
            policy_profile=policy_profile,
            mcp_profile=mcp_profile_value,
            work_provider=work_provider_value,
            runtime_provider=runtime_provider,
            runtime_provider_native=bool(runtime.get('native')),
            runtime_provider_strategy=str(runtime.get('strategy') or ''),
            runtime_provider_forced_override=bool(runtime.get('forced_override')),
            work_provider_ready=bool(work_provider_status.get('ready')),
            work_provider_single_master=str(work_provider_lock.get('single_master_provider', '')),
            work_provider_adapter_only=bool(work_provider_lock.get('adapter_only')),
            work_provider_authoritative=bool(work_provider_lock.get('authoritative_provider')),
            work_provider_allowed_in_current_mode=bool(
                work_provider_lock.get('allowed_in_current_mode')
            ),
            work_provider_control_plane_locked=bool(work_provider_lock.get('control_plane_locked')),
            work_provider_lock_violations=list(work_provider_lock.get('violations') or []),
            enforce_mcp_gates=bool(args.enforce_mcp_gates),
            mcp_gate_strict=bool(args.mcp_gate_strict),
            require_work_provider_ready=bool(args.require_work_provider_ready),
            enforce_single_master_lock=bool(args.enforce_single_master_lock),
            allow_adapter_work_provider=bool(args.allow_adapter_work_provider),
            evidence_tag=evidence_tag_value,
            weekly_metrics_path=weekly_metrics_path,
            steps=step_results,
        )
        if exit_code == 0:
            evidence.emit('Agentic workflow completed successfully.')
        else:
            evidence.emit('Agentic workflow completed with failures.')
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'agentic_workflow',
            extra={
                'status': status,
                'exit_code': exit_code,
                'profile': args.profile,
                'agent_id': agent,
                'trace_id': trace_id,
                'policy_profile': policy_profile,
                'mcp_profile': mcp_profile_value,
                'runtime_provider': runtime_provider,
                'runtime_provider_native': bool(runtime.get('native')),
                'runtime_provider_forced_override': bool(runtime.get('forced_override')),
                'enforce_mcp_gates': bool(args.enforce_mcp_gates),
                'mcp_gate_strict': bool(args.mcp_gate_strict),
                'enforce_single_master_lock': bool(args.enforce_single_master_lock),
                'allow_adapter_work_provider': bool(args.allow_adapter_work_provider),
                'work_provider_control_plane_locked': bool(
                    work_provider_lock.get('control_plane_locked')
                ),
                'work_provider_allowed_in_current_mode': bool(
                    work_provider_lock.get('allowed_in_current_mode')
                ),
                'work_provider_lock_violations_count': len(
                    list(work_provider_lock.get('violations') or [])
                ),
                'summary': str(summary_path) if summary_path else None,
                'weekly_metrics': str(weekly_metrics_path) if weekly_metrics_path else None,
            },
        )
        evidence.close(status=status, exit_code=exit_code)
    return exit_code


# ============================================================================
# Helpers
# ============================================================================


def _resolve_modes(args: SimpleNamespace) -> Tuple[str, str, str]:
    """Resolve policy/test/docs modes from profile and explicit overrides."""
    defaults = PROFILE_DEFAULTS.get(args.profile)
    if defaults is None:
        raise typer.BadParameter('profile must be one of: quick, standard, hardening.')
    policy_mode = str(args.policy_mode or defaults['policy_mode'])
    test_mode = str(args.test_mode or defaults['test_mode'])
    docs_mode = str(args.docs_mode or defaults['docs_mode'])
    if policy_mode not in _POLICY_MODES:
        raise typer.BadParameter('policy mode must be: none, fast, changed, full.')
    if test_mode not in _TEST_MODES:
        raise typer.BadParameter('test mode must be: none, changed-fast, changed, fast, full.')
    if docs_mode not in _DOCS_MODES:
        raise typer.BadParameter('docs mode must be: none, fast, full.')
    if args.bootstrap_priority < 0 or args.bootstrap_priority > 5:
        raise typer.BadParameter('bootstrap priority must be between 0 and 5.')
    if args.autopilot_cycles < 1:
        raise typer.BadParameter('autopilot cycles must be >= 1.')
    if args.autopilot_interval < 1:
        raise typer.BadParameter('autopilot interval must be >= 1.')
    return policy_mode, test_mode, docs_mode


def _resolve_policy_profile(profile: str) -> str:
    """Map workflow profile to runtime policy profile."""
    return _POLICY_PROFILE_MAP.get(profile, 'supervised')


def _resolve_mcp_profile(override: Optional[str], *, root: Path) -> str:
    """Resolve MCP profile for stage gates from explicit config/CLI input only."""
    candidate = str(override or '').strip()
    if not candidate:
        raise typer.BadParameter(
            '--mcp-profile is required; no implicit default mapping is allowed.'
        )
    try:
        assembly = load_mcp_assembly(root=root)
        return assembly.canonical_profile(candidate)
    except ConfigError as exc:
        raise typer.BadParameter(str(exc)) from exc


def _resolve_work_provider(
    override: Optional[str],
    *,
    mcp_profile: str,
    root: Path,
) -> Dict[str, object]:
    """Resolve provider and validate it matches MCP profile work-tracking selection."""
    status = resolve_work_provider_status(override)
    provider = str(status['provider'])
    try:
        assembly = load_mcp_assembly(root=root)
        selected = str(
            assembly.profile_provider_selection(mcp_profile).get('work_tracking', 'none')
        )
    except ConfigError as exc:
        raise typer.BadParameter(str(exc)) from exc
    if selected not in ('none', provider):
        message = (
            'work provider must match MCP profile work_tracking provider: '
            'profile={0} requires={1} got={2}'.format(mcp_profile, selected, provider)
        )
        raise typer.BadParameter(message)
    status['profile_work_tracking_provider'] = selected
    return status


def _resolve_runtime_provider(
    work_provider: str,
    runtime_provider: Optional[str] = None,
) -> Dict[str, object]:
    """Resolve runtime executor provider for automation commands."""
    return resolve_runtime_provider_shared(
        work_provider,
        runtime_provider=runtime_provider,
    )


def _resolve_agent_id(args: SimpleNamespace, evidence: EvidenceSession) -> str:
    """Resolve AGENT_ID with safe fallback."""
    candidate = (args.agent_id or os.environ.get('AGENT_ID') or '').strip()
    if candidate:
        return candidate
    fallback = 'agent-local'
    if evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='AGENT_ID not provided',
            decision='use default agent id agent-local',
            alternatives=['set AGENT_ID env', 'pass --agent-id'],
            reason='autopilot and claim operations require an agent identity',
            revisit=True,
        )
    evidence.emit('AGENT_ID not set; using agent-local.')
    return fallback


def _build_execution_env(
    *,
    root: Path,
    args: SimpleNamespace,
    agent_id: str,
    trace_id: str,
    policy_profile: str,
    evidence_tag: str,
    mcp_profile: str,
    work_provider: str,
    runtime_provider: str,
) -> Dict[str, str]:
    """Return subprocess environment aligned to one execution root."""
    env = dict(apply_pythonpath(root=root))
    _export_workflow_context_env(
        env=env,
        trace_id=trace_id,
        policy_profile=policy_profile,
        evidence_tag=evidence_tag,
        mcp_profile=mcp_profile,
        work_provider=work_provider,
        runtime_provider=runtime_provider,
    )
    env['AGENT_ID'] = agent_id
    if args.agents_dir:
        env['AGENTS_DIR'] = args.agents_dir
    return env


def _build_steps(
    args: SimpleNamespace,
    *,
    policy_mode: str,
    test_mode: str,
    docs_mode: str,
    workflow_id: str,
    runtime_provider: str,
    mcp_profile: str,
    work_provider: str,
    require_work_provider_ready: bool,
    enforce_single_master_lock: bool,
    allow_adapter_work_provider: bool,
    enforce_mcp_gates: bool,
    mcp_gate_strict: bool,
) -> List[Dict[str, object]]:
    """Build the workflow step list."""
    steps: List[Dict[str, object]] = []
    steps.append(
        {
            'label': 'Work provider readiness',
            'command': _build_work_provider_command(
                provider=work_provider,
                require_ready=require_work_provider_ready,
                mcp_profile=mcp_profile,
                enforce_single_master_lock=enforce_single_master_lock,
                allow_adapter_work_provider=allow_adapter_work_provider,
            ),
            'required': True,
        }
    )
    if enforce_mcp_gates:
        steps.append(
            {
                'label': 'MCP gate (plan)',
                'command': _build_mcp_gate_command(
                    profile=mcp_profile,
                    stage='plan',
                    strict=mcp_gate_strict,
                ),
                'required': True,
            }
        )
    steps.extend(
        _build_runtime_execution_steps(
            args=args,
            workflow_id=workflow_id,
            runtime_provider=runtime_provider,
        )
    )
    if enforce_mcp_gates:
        steps.append(
            {
                'label': 'MCP gate (edit)',
                'command': _build_mcp_gate_command(
                    profile=mcp_profile,
                    stage='edit',
                    strict=mcp_gate_strict,
                ),
                'required': True,
            }
        )

    policy_command = _build_policy_command(policy_mode)
    if policy_command is not None:
        steps.append(
            {
                'label': 'Policy gates ({0})'.format(policy_mode),
                'command': policy_command,
                'required': True,
            }
        )

    test_command = _build_test_command(test_mode)
    if test_command is not None:
        steps.append(
            {
                'label': 'Tests ({0})'.format(test_mode),
                'command': test_command,
                'required': True,
            }
        )

    docs_command = _build_docs_command(docs_mode)
    docs_auto_optimize_command = _build_docs_auto_optimize_command(docs_mode)
    if docs_auto_optimize_command is not None:
        steps.append(
            {
                'label': 'Docs auto optimize ({0})'.format(docs_mode),
                'command': docs_auto_optimize_command,
                'required': False,
            }
        )
    if docs_command is not None:
        steps.append(
            {
                'label': 'Docs checks ({0})'.format(docs_mode),
                'command': docs_command,
                'required': True,
            }
        )

    if enforce_mcp_gates:
        steps.append(
            {
                'label': 'MCP gate (validate)',
                'command': _build_mcp_gate_command(
                    profile=mcp_profile,
                    stage='validate',
                    strict=mcp_gate_strict,
                ),
                'required': True,
            }
        )

    if args.commit_plan:
        steps.append(
            {
                'label': 'Runtime commit plan ({0})'.format(runtime_provider),
                'command': _build_commit_command(
                    plan=True,
                    workflow_id=workflow_id,
                    git_config=args.git_config,
                    push=False,
                    runtime_provider=runtime_provider,
                ),
                'required': False,
            }
        )

    if args.commit_execute:
        if enforce_mcp_gates:
            steps.append(
                {
                    'label': 'MCP gate (release)',
                    'command': _build_mcp_gate_command(
                        profile=mcp_profile,
                        stage='release',
                        strict=mcp_gate_strict,
                    ),
                    'required': True,
                }
            )
        steps.append(
            {
                'label': 'Runtime commit execute ({0})'.format(runtime_provider),
                'command': _build_commit_command(
                    plan=False,
                    workflow_id=workflow_id,
                    git_config=args.git_config,
                    push=args.commit_push,
                    runtime_provider=runtime_provider,
                ),
                'required': True,
            }
        )

    return steps


def _build_runtime_init_step(*, runtime_provider: str) -> Dict[str, object]:
    """Build runtime initialization step from runtime provider adapter."""
    runtime_caps = _runtime_capabilities(runtime_provider)
    if not bool(runtime_caps.get('init_supported')):
        raise ConfigError(
            'Unsupported runtime provider for init step',
            key='runtime_provider',
            provider=str(runtime_provider),
        )
    init_builder = cast(
        RuntimeInitBuilder,
        _resolve_runtime_command_builder(
            runtime_provider=runtime_provider,
            builder_key='init',
            capability='init',
        ),
    )
    return init_builder()


def _build_runtime_execution_steps(
    *,
    args: SimpleNamespace,
    workflow_id: str,
    runtime_provider: str,
) -> List[Dict[str, object]]:
    """Build runtime execution steps from runtime provider adapter."""
    runtime_caps = _runtime_capabilities(runtime_provider)
    if not bool(runtime_caps.get('execution_supported')):
        raise ConfigError(
            'Unsupported runtime provider for execution steps',
            key='runtime_provider',
            provider=str(runtime_provider),
        )
    execution_builder = cast(
        RuntimeExecutionBuilder,
        _resolve_runtime_command_builder(
            runtime_provider=runtime_provider,
            builder_key='execution',
            capability='execution',
        ),
    )
    return execution_builder(args, workflow_id)


def _build_autopilot_command(args: SimpleNamespace, *, workflow_id: str) -> List[str]:
    """Build autopilot command for deterministic one-shot automation."""
    command = _build_agents_command(
        'autopilot',
        '--interval',
        str(args.autopilot_interval),
        '--max-cycles',
        str(args.autopilot_cycles),
        '--max-claims',
        '1',
        '--json-lines',
        '--json-tag',
        workflow_id,
        '--no-auto-commit',
        '--no-auto-commit-plan',
        '--no-auto-push',
    )
    if args.autopilot_sync_files:
        command.append('--sync-files')
    else:
        command.append('--no-sync-files')
    if args.git_config:
        command.extend(['--git-config', args.git_config])
    return command


def _build_policy_command(mode: str) -> Optional[List[str]]:
    """Build policy command."""
    if mode == 'none':
        return None
    command = [sys.executable, '-m', 'scripts.run.run_policy']
    if mode == 'fast':
        command.append('--fast')
    elif mode == 'changed':
        command.append('--changed-only')
    return command


def _build_work_provider_command(
    *,
    provider: str,
    require_ready: bool,
    mcp_profile: str,
    enforce_single_master_lock: bool,
    allow_adapter_work_provider: bool,
) -> List[str]:
    """Build work provider readiness check command."""
    command = [
        sys.executable,
        'scripts/run/run_work_tracking_provider.py',
        '--provider',
        provider,
        '--mcp-profile',
        mcp_profile,
        '--json-output',
    ]
    if require_ready:
        command.append('--require-ready')
    if enforce_single_master_lock:
        command.append('--enforce-single-master')
    else:
        command.append('--allow-non-master')
    if allow_adapter_work_provider:
        command.append('--allow-adapter-mode')
    else:
        command.append('--disallow-adapter-mode')
    return command


def _build_test_command(mode: str) -> Optional[List[str]]:
    """Build test command."""
    if mode == 'none':
        return None
    if mode == 'changed-fast':
        return [sys.executable, '-m', 'scripts.run.run_changed_tests', '--fast']
    if mode == 'changed':
        return [sys.executable, '-m', 'scripts.run.run_changed_tests']
    command = [sys.executable, '-m', 'scripts.run.run_tests']
    if mode == 'fast':
        command.append('--fast')
    return command


def _build_docs_command(mode: str) -> Optional[List[str]]:
    """Build docs command."""
    if mode == 'none':
        return None
    if mode == 'fast':
        return [sys.executable, '-m', 'scripts.run.run_doc_checks_fast']
    return [sys.executable, '-m', 'scripts.run.run_doc_checks']


def _build_docs_auto_optimize_command(mode: str) -> Optional[List[str]]:
    """Build docs auto-optimization command."""
    if mode == 'none':
        return None
    command = [
        sys.executable,
        '-m',
        'scripts.maintenance.auto_optimize_docs',
        '--apply',
        '--checks',
        '--workflow-skip-likec4',
        '--compare-cache',
    ]
    if mode == 'full':
        command.append('--fallback-full-scope')
    return command


def _build_commit_command(
    *,
    plan: bool,
    workflow_id: str,
    git_config: str,
    push: bool,
    runtime_provider: str,
) -> List[str]:
    """Build runtime-provider commit command."""
    runtime_caps = _runtime_capabilities(runtime_provider)
    if not bool(runtime_caps.get('commit_supported')):
        raise ConfigError(
            'Unsupported runtime provider for commit command',
            key='runtime_provider',
            provider=str(runtime_provider),
        )
    commit_builder = cast(
        RuntimeCommitBuilder,
        _resolve_runtime_command_builder(
            runtime_provider=runtime_provider,
            builder_key='commit',
            capability='commit',
        ),
    )
    return commit_builder(plan, workflow_id, git_config, push)


def _build_mcp_gate_command(*, profile: str, stage: str, strict: bool) -> List[str]:
    """Build MCP stage gate command."""
    command = [
        sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'gate',
        '--profile',
        profile,
        '--stage',
        stage,
        '--json',
    ]
    if strict:
        command.append('--strict')
    return command


def _build_runtime_init_step_control_plane() -> Dict[str, object]:
    """Build runtime init step for the `control_plane` runtime provider."""
    return {
        'label': 'Runtime init (control_plane)',
        'command': _build_agents_command('init'),
        'required': True,
    }


def _build_runtime_execution_steps_control_plane(
    args: SimpleNamespace,
    workflow_id: str,
) -> List[Dict[str, object]]:
    """Build runtime execution steps for the `control_plane` runtime provider."""
    return [
        {
            'label': 'Runtime health check (control_plane)',
            'command': _build_agents_command('doctor', '--json-lines'),
            'required': True,
        },
        {
            'label': 'Runtime autopilot (control_plane)',
            'command': _build_autopilot_command(args, workflow_id=workflow_id),
            'required': True,
        },
    ]


def _build_runtime_commit_command_control_plane(
    plan: bool,
    workflow_id: str,
    git_config: str,
    push: bool,
) -> List[str]:
    """Build runtime commit command for the `control_plane` runtime provider."""
    command = _build_agents_command('commit', '--json-lines', '--json-tag', workflow_id)
    if plan:
        command.append('--plan')
        return command
    if push:
        command.append('--push')
    else:
        command.append('--no-push')
    if git_config:
        command.extend(['--git-config', git_config])
    return command


def _build_runtime_provider_status_command(
    *,
    provider: str,
    require_ready: bool,
) -> List[str]:
    """Build runtime provider status command for adapter-backed runtimes."""
    command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_provider',
        '--provider',
        provider,
        '--json-output',
        '--allow-non-master',
        '--allow-adapter-mode',
    ]
    if require_ready:
        command.append('--require-ready')
    return command


def _build_runtime_gitlab_autopilot_command(*, workflow_id: str) -> List[str]:
    """Build GitLab runtime autopilot command using provider-adapter sync."""
    _ = workflow_id
    return _build_runtime_adapter_autopilot_command(provider='gitlab')


def _build_runtime_youtrack_autopilot_command(*, workflow_id: str) -> List[str]:
    """Build YouTrack runtime autopilot command using provider-adapter sync."""
    _ = workflow_id
    return _build_runtime_adapter_autopilot_command(provider='youtrack')


def _build_runtime_adapter_autopilot_command(*, provider: str) -> List[str]:
    """Build runtime autopilot command for adapter-backed work providers."""
    provider_token = str(provider).strip().lower()
    return [
        sys.executable,
        '-m',
        'scripts.maintenance.sync_refactor_opportunity_tasks',
        '--work-provider',
        provider_token,
        '--max-actions',
        '1',
        '--report-json',
        refactor_opportunity_tasks_runtime_json(provider_token),
    ]


def _build_runtime_init_step_gitlab() -> Dict[str, object]:
    """Build runtime init step for the `gitlab` runtime provider."""
    return _build_runtime_adapter_init_step(provider='gitlab')


def _build_runtime_init_step_youtrack() -> Dict[str, object]:
    """Build runtime init step for the `youtrack` runtime provider."""
    return _build_runtime_adapter_init_step(provider='youtrack')


def _build_runtime_adapter_init_step(*, provider: str) -> Dict[str, object]:
    """Build runtime init step for adapter-backed work providers."""
    provider_token = str(provider).strip().lower()
    return {
        'label': 'Runtime init ({0})'.format(provider_token),
        'command': _build_runtime_provider_status_command(
            provider=provider_token,
            require_ready=False,
        ),
        'required': True,
    }


def _build_runtime_execution_steps_gitlab(
    args: SimpleNamespace,
    workflow_id: str,
) -> List[Dict[str, object]]:
    """Build runtime execution steps for the `gitlab` runtime provider."""
    return _build_runtime_adapter_execution_steps(
        args=args,
        workflow_id=workflow_id,
        provider='gitlab',
    )


def _build_runtime_execution_steps_youtrack(
    args: SimpleNamespace,
    workflow_id: str,
) -> List[Dict[str, object]]:
    """Build runtime execution steps for the `youtrack` runtime provider."""
    return _build_runtime_adapter_execution_steps(
        args=args,
        workflow_id=workflow_id,
        provider='youtrack',
    )


def _build_runtime_adapter_execution_steps(
    *,
    args: SimpleNamespace,
    workflow_id: str,
    provider: str,
) -> List[Dict[str, object]]:
    """Build runtime execution steps for adapter-backed work providers."""
    _ = workflow_id
    provider_token = str(provider).strip().lower()
    require_ready = bool(getattr(args, 'require_work_provider_ready', True))
    return [
        {
            'label': 'Runtime health check ({0})'.format(provider_token),
            'command': _build_runtime_provider_status_command(
                provider=provider_token,
                require_ready=require_ready,
            ),
            'required': True,
        },
        {
            'label': 'Runtime autopilot ({0})'.format(provider_token),
            'command': _build_runtime_adapter_autopilot_command(provider=provider_token),
            'required': True,
        },
    ]


def _build_runtime_commit_command_gitlab(
    plan: bool,
    workflow_id: str,
    git_config: str,
    push: bool,
) -> List[str]:
    """Build runtime commit command for the `gitlab` runtime provider."""
    _ = workflow_id
    _ = git_config
    report_suffix = 'plan' if plan else ('apply' if push else 'dry-run')
    target_provider = _resolve_runtime_sync_target_provider(source_provider='gitlab')
    command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_state_mirror',
        '--source-provider',
        'gitlab',
        '--target-provider',
        target_provider,
        '--owner',
        'agentic-workflow-runtime-gitlab',
        '--report-json',
        work_tracking_state_mirror_runtime_json('gitlab', report_suffix),
    ]
    if push:
        command.extend(['--apply', '--prune-stale'])
    return command


def _resolve_runtime_sync_target_provider(*, source_provider: str) -> str:
    """Resolve one non-control-plane sync target provider for runtime bridge steps."""
    source = str(source_provider or '').strip().lower() or default_master_provider()
    return default_adapter_provider(source, exclude=('control_plane',))


def _build_runtime_commit_command_youtrack(
    plan: bool,
    workflow_id: str,
    git_config: str,
    push: bool,
) -> List[str]:
    """Build runtime commit command for the `youtrack` runtime provider."""
    _ = workflow_id
    _ = git_config
    report_suffix = 'plan' if plan else ('apply' if push else 'dry-run')
    target_provider = _resolve_runtime_sync_target_provider(source_provider='youtrack')
    command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_state_mirror',
        '--source-provider',
        'youtrack',
        '--target-provider',
        target_provider,
        '--owner',
        'agentic-workflow-runtime-youtrack',
        '--report-json',
        work_tracking_state_mirror_runtime_json('youtrack', report_suffix),
    ]
    if push:
        command.extend(['--apply', '--prune-stale'])
    return command


def _build_runtime_noop_command(*, action: str, workflow_id: str) -> List[str]:
    """Build deterministic no-op runtime command for prototype execution.

    Args:
        action (str): Logical runtime action name.
        workflow_id (str): Workflow id for log correlation.

    Returns:
        List[str]: Command list that exits quickly without state mutation.
    """
    _ = action
    _ = workflow_id
    return [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_daily_reconcile',
        '--help',
    ]


def _build_runtime_init_step_noop() -> Dict[str, object]:
    """Build runtime init step for the `noop` runtime provider."""
    return {
        'label': 'Runtime init (noop)',
        'command': _build_runtime_noop_command(action='init', workflow_id=''),
        'required': True,
    }


def _build_runtime_execution_steps_noop(
    args: SimpleNamespace,
    workflow_id: str,
) -> List[Dict[str, object]]:
    """Build runtime execution steps for the `noop` runtime provider."""
    _ = args
    return [
        {
            'label': 'Runtime health check (noop)',
            'command': _build_runtime_noop_command(
                action='health-check',
                workflow_id=workflow_id,
            ),
            'required': True,
        },
        {
            'label': 'Runtime autopilot (noop)',
            'command': _build_runtime_noop_command(
                action='autopilot',
                workflow_id=workflow_id,
            ),
            'required': True,
        },
    ]


def _build_runtime_commit_command_noop(
    plan: bool,
    workflow_id: str,
    git_config: str,
    push: bool,
) -> List[str]:
    """Build runtime commit command for the `noop` runtime provider."""
    _ = plan
    _ = git_config
    _ = push
    return _build_runtime_noop_command(action='commit', workflow_id=workflow_id)


_RUNTIME_COMMAND_BUILDERS: Dict[str, Dict[str, Callable[..., object]]] = {
    'control_plane': {
        'init': _build_runtime_init_step_control_plane,
        'execution': _build_runtime_execution_steps_control_plane,
        'commit': _build_runtime_commit_command_control_plane,
    },
    'gitlab': {
        'init': _build_runtime_init_step_gitlab,
        'execution': _build_runtime_execution_steps_gitlab,
        'commit': _build_runtime_commit_command_gitlab,
    },
    'youtrack': {
        'init': _build_runtime_init_step_youtrack,
        'execution': _build_runtime_execution_steps_youtrack,
        'commit': _build_runtime_commit_command_youtrack,
    },
    'noop': {
        'init': _build_runtime_init_step_noop,
        'execution': _build_runtime_execution_steps_noop,
        'commit': _build_runtime_commit_command_noop,
    },
}


def _resolve_runtime_command_builder(
    *,
    runtime_provider: str,
    builder_key: str,
    capability: str,
) -> Callable[..., object]:
    """Resolve one runtime command builder from provider registry.

    Args:
        runtime_provider (str): Runtime provider token.
        builder_key (str): Registry key (`init`, `execution`, `commit`).
        capability (str): Capability token used in error messages.

    Raises:
        ConfigError: Raised when no builder exists for provider/capability.

    Returns:
        Callable[..., object]: Provider-specific runtime command builder.
    """
    provider_builders = _RUNTIME_COMMAND_BUILDERS.get(runtime_provider)
    if not isinstance(provider_builders, dict):
        message = 'Runtime {0} command builder missing'.format(capability)
        raise ConfigError(
            message,
            key='runtime_provider',
            provider=str(runtime_provider),
        )
    candidate = provider_builders.get(builder_key)
    if not callable(candidate):
        message = 'Runtime {0} command builder missing'.format(capability)
        raise ConfigError(
            message,
            key='runtime_provider',
            provider=str(runtime_provider),
        )
    return cast(Callable[..., object], candidate)


def _run_steps(
    steps: List[Dict[str, object]],
    *,
    root: Path,
    env: Dict[str, str],
    execute,
    evidence: EvidenceSession,
    results: List[Dict[str, object]],
    continue_on_failure: bool,
) -> int:
    """Run workflow steps and return first required failure code."""
    records, exit_code = run_labeled_steps_with_records(
        steps,
        cwd=root,
        env=env,
        emit=evidence.emit,
        execute=execute,
        continue_on_failure=continue_on_failure,
        emit_failure_for_required=True,
    )
    results.extend(records)
    return exit_code


def _write_summary(
    *,
    evidence: EvidenceSession,
    started_at: str,
    finished_at: str,
    agent_id: str,
    profile: str,
    policy_mode: str,
    test_mode: str,
    docs_mode: str,
    workflow_id: str,
    trace_id: str,
    policy_profile: str,
    mcp_profile: str,
    work_provider: str,
    runtime_provider: str,
    runtime_provider_native: bool,
    runtime_provider_strategy: str,
    runtime_provider_forced_override: bool,
    work_provider_ready: bool,
    work_provider_single_master: str,
    work_provider_adapter_only: bool,
    work_provider_authoritative: bool,
    work_provider_allowed_in_current_mode: bool,
    work_provider_control_plane_locked: bool,
    work_provider_lock_violations: List[str],
    enforce_mcp_gates: bool,
    mcp_gate_strict: bool,
    require_work_provider_ready: bool,
    enforce_single_master_lock: bool,
    allow_adapter_work_provider: bool,
    evidence_tag: str,
    weekly_metrics_path: Optional[Path],
    steps: List[Dict[str, object]],
) -> Optional[Path]:
    """Write workflow summary json to evidence directory."""
    if not evidence.evidence_dir:
        return None
    path = evidence.evidence_dir / 'agentic-workflow-summary.json'
    evidence_refs = _collect_summary_evidence_refs(evidence.evidence_dir, exclude=(path.name,))
    payload = {
        'started_at': started_at,
        'finished_at': finished_at,
        'agent_id': agent_id,
        'profile': profile,
        'policy_mode': policy_mode,
        'test_mode': test_mode,
        'docs_mode': docs_mode,
        'workflow_id': workflow_id,
        'trace_id': trace_id,
        'policy_profile': policy_profile,
        'mcp_profile': mcp_profile,
        'work_provider': work_provider,
        'runtime_provider': runtime_provider,
        'runtime_provider_native': runtime_provider_native,
        'runtime_provider_strategy': runtime_provider_strategy,
        'runtime_provider_forced_override': runtime_provider_forced_override,
        'work_provider_ready': work_provider_ready,
        'work_provider_control_plane': {
            'single_master_provider': work_provider_single_master,
            'adapter_only': work_provider_adapter_only,
            'authoritative_provider': work_provider_authoritative,
            'allowed_in_current_mode': work_provider_allowed_in_current_mode,
            'control_plane_locked': work_provider_control_plane_locked,
            'violations': list(work_provider_lock_violations),
        },
        'enforce_mcp_gates': enforce_mcp_gates,
        'mcp_gate_strict': mcp_gate_strict,
        'require_work_provider_ready': require_work_provider_ready,
        'enforce_single_master_lock': enforce_single_master_lock,
        'allow_adapter_work_provider': allow_adapter_work_provider,
        'evidence_tag': evidence_tag,
        'required_reading': list(AGENT_GUIDE_REQUIRED_READING),
        'evidence_refs': evidence_refs,
        'next_steps': _build_summary_next_steps(
            steps=steps,
            evidence_dir=evidence.evidence_dir,
        ),
        'weekly_metrics': _to_rel_path(evidence, weekly_metrics_path),
        'steps': steps,
    }
    write_json_mapping(path, payload, ensure_parent=True, sort_keys=True)
    return path


def _write_weekly_metrics(
    *,
    evidence: EvidenceSession,
    root: Path,
    env: Dict[str, str],
    started_at: str,
    finished_at: str,
    step_results: List[Dict[str, object]],
    trace_id: str,
    workflow_id: str,
    policy_profile: str,
    runtime_provider: str,
) -> Optional[Path]:
    """Write lightweight weekly workflow metrics."""
    _ = env
    if not evidence.evidence_dir:
        return None
    runtime_caps = _runtime_capabilities(runtime_provider)
    chronicle_file: Optional[Path] = None
    chronicle_rows: List[Dict[str, object]] = []
    if bool(runtime_caps.get('events_supported')):
        chronicle_file = resolve_shared_chronicle_file(root)
        chronicle_rows = load_transition_chronicle_rows(chronicle_file)
    now = datetime.now(timezone.utc)
    week_start = (now - timedelta(days=now.weekday())).replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )
    added_at: Dict[str, datetime] = {}
    lead_times: List[float] = []
    tasks_added = 0
    tasks_done = 0
    for event in chronicle_rows:
        event_type = chronicle_event_type(event)
        task_id = chronicle_event_task_id(event)
        status = chronicle_event_status(event)
        when = chronicle_event_timestamp(event)
        if when and when < week_start:
            continue
        if event_type == 'task.add':
            tasks_added += 1
            if task_id and when and task_id not in added_at:
                added_at[task_id] = when
            continue
        if event_type in ('task.move', 'release') and status == 'done':
            tasks_done += 1
            if task_id and when and task_id in added_at:
                duration_seconds = (when - added_at[task_id]).total_seconds()
                if duration_seconds >= 0:
                    lead_times.append(duration_seconds)

    required_steps = [step for step in step_results if bool(step.get('required', True))]
    required_failures = [step for step in required_steps if int(step.get('exit_code') or 0) != 0]
    all_failures = [step for step in step_results if int(step.get('exit_code') or 0) != 0]
    revisit_count = _count_revisit_assumptions(evidence.evidence_dir / 'assumptions.json')
    lead_time_avg = None
    if lead_times:
        lead_time_avg = sum(lead_times) / float(len(lead_times))
    payload = {
        'generated_at': _utc_now(),
        'trace_id': trace_id,
        'workflow_id': workflow_id,
        'policy_profile': policy_profile,
        'window': {
            'week_start_utc': week_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
            'started_at': started_at,
            'finished_at': finished_at,
        },
        'throughput': {
            'tasks_added': tasks_added,
            'tasks_done': tasks_done,
        },
        'lead_time_seconds': {
            'count': len(lead_times),
            'avg': round(lead_time_avg, 3) if lead_time_avg is not None else None,
            'min': round(min(lead_times), 3) if lead_times else None,
            'max': round(max(lead_times), 3) if lead_times else None,
        },
        'gates': {
            'required_steps': len(required_steps),
            'required_failures': len(required_failures),
            'required_failure_rate': round(
                float(len(required_failures)) / float(len(required_steps)),
                3,
            )
            if required_steps
            else 0.0,
            'all_failures': len(all_failures),
        },
        'feedback': {
            'revisit_assumptions': revisit_count,
        },
        'sources': {
            'chronicle': _to_rel_path(root, chronicle_file) if chronicle_file else None,
        },
    }
    path = evidence.evidence_dir / 'weekly-metrics.json'
    write_json_mapping(path, payload, ensure_parent=True, sort_keys=True)
    return path


def _count_revisit_assumptions(path: Path) -> int:
    """Count assumption records marked for revisit."""
    if not path.exists():
        return 0
    try:
        payload = load_json_document(path)
    except (OSError, UnicodeDecodeError, ValueError):
        return 0
    if not isinstance(payload, list):
        return 0
    count = 0
    for entry in payload:
        if isinstance(entry, dict) and bool(entry.get('revisit')):
            count += 1
    return count


def _collect_summary_evidence_refs(
    evidence_dir: Optional[Path],
    *,
    exclude: Tuple[str, ...] = (),
) -> List[str]:
    """Return deterministic evidence-dir file references for workflow summaries."""
    if evidence_dir is None or not evidence_dir.exists():
        return []
    excluded = frozenset(str(name).strip() for name in exclude if str(name).strip())
    refs: List[str] = []
    for path in sorted(evidence_dir.rglob('*')):
        if not path.is_file():
            continue
        rel = path.relative_to(evidence_dir).as_posix()
        if rel in excluded:
            continue
        refs.append(rel)
    return refs


def _build_summary_next_steps(
    *,
    steps: List[Dict[str, object]],
    evidence_dir: Optional[Path],
) -> List[str]:
    """Return deterministic next-step guidance derived from workflow results."""
    required_failures = [
        str(step.get('label') or '').strip()
        for step in steps
        if bool(step.get('required', True)) and int(step.get('exit_code') or 0) != 0
    ]
    optional_failures = [
        str(step.get('label') or '').strip()
        for step in steps
        if not bool(step.get('required', True)) and int(step.get('exit_code') or 0) != 0
    ]
    next_steps: List[str] = []
    if required_failures:
        next_steps.append(
            'Fix and rerun required workflow steps: {0}.'.format(', '.join(required_failures))
        )
    if optional_failures:
        next_steps.append(
            'Review optional step failures and decide whether to remediate: {0}.'.format(
                ', '.join(optional_failures)
            )
        )
    if evidence_dir is not None:
        revisit_count = _count_revisit_assumptions(evidence_dir / 'assumptions.json')
        if revisit_count:
            next_steps.append(
                'Revisit {0} recorded assumptions before promoting the workflow output.'.format(
                    revisit_count
                )
            )
    if not next_steps:
        next_steps.append('Review evidence bundle and complete integration or release handoff.')
    return next_steps


def _parse_ts(raw: str) -> Optional[datetime]:
    """Parse a UTC timestamp from event logs."""
    return parse_utc_timestamp(raw)


def _to_rel_path(base: object, path: Optional[Path]) -> Optional[str]:
    """Return path relative to a base path when possible."""
    if path is None:
        return None
    base_path: Optional[Path] = None
    if isinstance(base, Path):
        base_path = base
    elif isinstance(base, EvidenceSession):
        base_path = base.evidence_dir
        if base_path is None:
            return str(path)
    if base_path is None:
        return str(path)
    try:
        return str(path.relative_to(base_path))
    except ValueError:
        return str(path)


def _utc_now() -> str:
    """Return utc now."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _export_workflow_context_env(
    *,
    env: Dict[str, str],
    trace_id: str,
    policy_profile: str,
    evidence_tag: str,
    mcp_profile: str,
    work_provider: str,
    runtime_provider: str,
) -> None:
    """Export workflow context env vars."""
    payload = {
        'TRACE_ID': str(trace_id),
        'POLICY_PROFILE': str(policy_profile),
        'EVIDENCE_TAG': str(evidence_tag),
        'MCP_PROFILE': str(mcp_profile),
        'WORK_PROVIDER': str(work_provider),
        'RUNTIME_PROVIDER': str(runtime_provider),
    }
    for key, value in payload.items():
        env['DI_EFFECT_AGENTIC_{0}'.format(key)] = value


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
