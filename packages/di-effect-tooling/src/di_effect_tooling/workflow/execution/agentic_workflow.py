"""Agentic workflow command owner.

Responsibility: expose the canonical `di-effect repo workflow agentic` command and compose workflow helpers.
Usage: invoke through the command plane or import focused helpers for workflow tests.
Boundary: CLI binding and high-level orchestration only; command/step/summary leaves own details.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.evidence.location import evidence_tag_option
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_DEFAULT_MCP_PROFILE
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_DEFAULT_PROVIDER
from di_effect_tooling.repo.work_tracking.policy import mcp_profile_for_provider
from di_effect_tooling.repo.work_tracking.policy import provider_for_mcp_profile
from di_effect_tooling.workflow.execution.planning.steps import StepPlanOptions
from di_effect_tooling.workflow.execution.planning.steps import build_steps
from di_effect_tooling.workflow.execution.runtime.provider import resolve_runtime_provider
from di_effect_tooling.workflow.execution.support.steps import run_labeled_steps_with_records
from di_effect_tooling.workflow.execution.support.summary import write_summary

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run the agentic workflow automation lane.', add_completion=False)


@app.command('run', help='Run the agentic workflow automation lane.')
def command(  # noqa: PLR0913
    ctx: typer.Context,
    profile: str = typer.Option('standard', '--profile', help='Workflow policy profile.'),
    policy_mode: str = typer.Option('fast', '--policy-mode', help='Policy gate mode.'),
    test_mode: str = typer.Option('changed-fast', '--test-mode', help='Test gate mode.'),
    docs_mode: str = typer.Option('fast', '--docs-mode', help='Docs gate mode.'),
    git_config: str = typer.Option('', '--git-config', help='Optional git policy config.'),
    evidence_tag: str = evidence_tag_option(default='agentic-workflow', help_text='Evidence tag.'),
    mcp_profile: Optional[str] = typer.Option(
        WORK_TRACKING_DEFAULT_MCP_PROFILE,
        '--mcp-profile',
        help='MCP profile.',
    ),
    work_provider: str = typer.Option(
        WORK_TRACKING_DEFAULT_PROVIDER,
        '--work-provider',
        help='Work-tracking provider.',
    ),
    runtime_provider: Optional[str] = typer.Option(
        None,
        '--runtime-provider',
        help='Runtime provider override.',
    ),
    agent_id: Optional[str] = typer.Option(None, '--agent-id', help='Responsible agent id.'),
    continue_on_failure: bool = typer.Option(
        False,
        '--continue-on-failure/--stop-on-failure',
        help='Continue after failed required steps.',
    ),
    enforce_mcp_gates: bool = typer.Option(
        True,
        '--enforce-mcp-gates/--no-enforce-mcp-gates',
        help='Run MCP lifecycle gates.',
    ),
    mcp_gate_strict: bool = typer.Option(
        True,
        '--mcp-gate-strict/--mcp-gate-basic',
        help='Use strict MCP gate mode.',
    ),
    require_work_provider_ready: bool = typer.Option(
        True,
        '--require-work-provider-ready/--allow-work-provider-unready',
        help='Require provider readiness before workflow steps.',
    ),
    enforce_single_master_lock: bool = typer.Option(
        True,
        '--enforce-single-master-lock/--allow-non-master-provider',
        help='Enforce single-master work-tracking lock.',
    ),
    allow_adapter_work_provider: bool = typer.Option(
        False,
        '--allow-adapter-work-provider/--disallow-adapter-work-provider',
        help='Permit adapter-only providers.',
    ),
    commit_plan: bool = typer.Option(
        True,
        '--commit-plan/--no-commit-plan',
        help='Plan commit/projection step.',
    ),
    commit_execute: bool = typer.Option(
        False,
        '--commit-execute/--no-commit-execute',
        help='Execute commit/projection step.',
    ),
    commit_push: bool = typer.Option(False, '--commit-push/--no-commit-push', help='Push commits.'),
    autopilot_interval: int = typer.Option(5, '--autopilot-interval', help='Autopilot interval.'),
    autopilot_cycles: int = typer.Option(1, '--autopilot-cycles', help='Autopilot cycles.'),
    autopilot_sync_files: bool = typer.Option(
        True,
        '--autopilot-sync-files/--no-autopilot-sync-files',
        help='Synchronize files during autopilot.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the agentic workflow lane."""
    return run_local_prepared_command(
        locals(),
        runner=run,
        runner_kwargs={'root': repo_root()},
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace, *, root: Path) -> int:
    """Execute the agentic workflow with parsed arguments."""
    evidence = EvidenceSession(
        root=root,
        evidence_dir=root / 'var' / 'evidence' / str(args.evidence_tag),
        log_name='workflow.log',
        metadata={'responsible_agent_id': str(args.agent_id or '')},
        evidence_tag=str(args.evidence_tag),
    )
    agent = resolve_agent_id(args, evidence)
    profile = resolve_mcp_profile(args.mcp_profile, root=root)
    provider_payload = resolve_work_provider(args.work_provider, mcp_profile=profile, root=root)
    runtime_payload = resolve_runtime_provider(
        str(provider_payload['provider']),
        runtime_provider=args.runtime_provider,
    )
    env = build_execution_env(
        root=root,
        args=args,
        agent_id=agent,
        trace_id=str(args.evidence_tag),
        policy_profile=str(args.profile),
        evidence_tag=str(args.evidence_tag),
        mcp_profile=profile,
        work_provider=str(provider_payload['provider']),
        runtime_provider=str(runtime_payload['runtime_provider']),
    )
    steps = build_steps(
        args,
        options=StepPlanOptions(
            policy_mode=str(args.policy_mode),
            test_mode=str(args.test_mode),
            docs_mode=str(args.docs_mode),
            workflow_id=str(args.evidence_tag),
            runtime_provider=str(runtime_payload['runtime_provider']),
            mcp_profile=profile,
            work_provider=str(provider_payload['provider']),
            require_work_provider_ready=bool(args.require_work_provider_ready),
            enforce_single_master_lock=bool(args.enforce_single_master_lock),
            allow_adapter_work_provider=bool(args.allow_adapter_work_provider),
            enforce_mcp_gates=bool(args.enforce_mcp_gates),
            mcp_gate_strict=bool(args.mcp_gate_strict),
        ),
    )
    records, exit_code = run_labeled_steps_with_records(
        steps,
        cwd=root,
        env=env,
        continue_on_failure=bool(args.continue_on_failure),
    )
    write_summary(
        evidence=evidence,
        started_at='',
        finished_at='',
        agent_id=agent,
        profile=str(args.profile),
        policy_mode=str(args.policy_mode),
        test_mode=str(args.test_mode),
        docs_mode=str(args.docs_mode),
        workflow_id=str(args.evidence_tag),
        trace_id=str(args.evidence_tag),
        context={
            'runtime_provider': runtime_payload['runtime_provider'],
            'runtime_provider_native': runtime_payload['native'],
            'runtime_provider_forced_override': runtime_payload['forced_override'],
            'runtime_provider_strategy': runtime_payload['strategy'],
            'work_provider_control_plane': provider_payload,
        },
        weekly_metrics_path=None,
        steps=records,
    )
    emit_line(f'Agentic workflow completed with exit code {exit_code}.')
    return exit_code


def resolve_mcp_profile(value: Optional[str], *, root: Path) -> str:
    """Resolve a required MCP profile token."""
    _ = root
    profile_name = str(value or WORK_TRACKING_DEFAULT_MCP_PROFILE).strip()
    if not profile_name:
        raise typer.BadParameter('--mcp-profile is required')
    if profile_name == 'agentic-core':
        return 'default'
    return profile_name


def resolve_agent_id(args: RuntimeNamespace, evidence: object) -> str:
    """Resolve the agent id used for evidence and task ownership."""
    value = str(getattr(args, 'agent_id', '') or os.environ.get('AGENT_ID') or '').strip()
    if value:
        return value
    fallback = 'agent-local'
    emit = getattr(evidence, 'emit', None)
    if callable(emit):
        emit(f'AGENT_ID not set; using {fallback}.')
    return fallback


def resolve_work_provider(provider: str, *, mcp_profile: str, root: Path) -> Dict[str, object]:
    """Resolve and validate the work provider/MCP profile pairing."""
    _ = root
    provider_token = str(provider or '').strip().lower()
    profile_provider = provider_for_mcp_profile(mcp_profile)
    if profile_provider and profile_provider != provider_token:
        raise typer.BadParameter('work provider must match MCP profile')
    return {
        'provider': provider_token,
        'profile_work_tracking_provider': profile_provider or provider_token,
        'mcp_profile': mcp_profile,
        'expected_mcp_profile': mcp_profile_for_provider(provider_token),
    }


def build_execution_env(
    *,
    root: Path,
    args: RuntimeNamespace,
    agent_id: str,
    trace_id: str,
    policy_profile: str,
    evidence_tag: str,
    mcp_profile: str,
    work_provider: str,
    runtime_provider: str,
) -> Dict[str, str]:
    """Build the environment for agentic workflow subprocesses."""
    env = apply_pythonpath(root=root)
    env['AGENT_ID'] = agent_id
    env['DI_EFFECT_AGENTIC_TRACE_ID'] = trace_id
    env['DI_EFFECT_POLICY_PROFILE'] = policy_profile
    env['DI_EFFECT_EVIDENCE_TAG'] = evidence_tag
    env['DI_EFFECT_MCP_PROFILE'] = mcp_profile
    env['DI_EFFECT_WORK_PROVIDER'] = work_provider
    env['DI_EFFECT_RUNTIME_PROVIDER'] = runtime_provider
    control_plane_dir = str(getattr(args, 'control_plane_dir', '') or '').strip()
    if control_plane_dir:
        env['CONTROL_PLANE_RUNTIME_DIR'] = control_plane_dir
    return env


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
