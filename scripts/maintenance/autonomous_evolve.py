"""Run an unattended auto-repair and evolution cycle."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


PROFILE_DEFAULTS: Dict[str, Dict[str, object]] = {
    'daily': {
        'policy_mode': 'fast',
        'test_mode': 'none',
        'docs': False,
        'maintenance': False,
        'sync': True,
    },
    'weekly': {
        'policy_mode': 'full',
        'test_mode': 'fast',
        'docs': False,
        'maintenance': True,
        'sync': True,
    },
    'full': {
        'policy_mode': 'full',
        'test_mode': 'full',
        'docs': True,
        'maintenance': True,
        'sync': True,
    },
}

SYNC_DOC_STEP_NAMES = {
    'normalize_markdown_reference_breaks',
    'style_opportunity_autopilot',
    'auto_optimize_docs',
    'fix_doc_format',
    'update_design_doc_counts',
}

_DEFAULTS = SimpleNamespace(
    profile='daily',
    policy_mode=None,
    test_mode=None,
    skip_sync=False,
    skip_maintenance=False,
    skip_policy=False,
    skip_tests=False,
    skip_docs=False,
    clean_artifacts=False,
    clean_var=False,
    clean_tools=False,
    fail_on_revisit=True,
    commit=False,
    commit_message='chore(autonomous): maintenance sync',
    continue_on_failure=False,
    verbose_output=False,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run an unattended auto-repair and evolution cycle.', add_completion=False)

# Helpers


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    profile: str = typer.Option(
        _DEFAULTS.profile,
        '--profile',
        help='Execution profile: daily, weekly, or full.',
    ),
    policy_mode: Optional[str] = typer.Option(
        _DEFAULTS.policy_mode,
        '--policy-mode',
        help='Policy mode override.',
    ),
    test_mode: Optional[str] = typer.Option(
        _DEFAULTS.test_mode,
        '--test-mode',
        help='Test mode override.',
    ),
    skip_sync: bool = typer.Option(
        _DEFAULTS.skip_sync,
        '--skip-sync',
        help='Skip sync steps.',
    ),
    skip_maintenance: bool = typer.Option(
        _DEFAULTS.skip_maintenance,
        '--skip-maintenance',
        help='Skip maintenance steps.',
    ),
    skip_policy: bool = typer.Option(
        _DEFAULTS.skip_policy,
        '--skip-policy',
        help='Skip policy checks.',
    ),
    skip_tests: bool = typer.Option(
        _DEFAULTS.skip_tests,
        '--skip-tests',
        help='Skip test execution.',
    ),
    skip_docs: bool = typer.Option(
        _DEFAULTS.skip_docs,
        '--skip-docs',
        help='Skip docs build.',
    ),
    clean_artifacts: bool = typer.Option(
        _DEFAULTS.clean_artifacts,
        '--clean-artifacts',
        help='Clean artifact directories before running.',
    ),
    clean_var: bool = typer.Option(
        _DEFAULTS.clean_var,
        '--clean-var',
        help='Clean var/ before running.',
    ),
    clean_tools: bool = typer.Option(
        _DEFAULTS.clean_tools,
        '--clean-tools',
        help='Clean var/tools state before running.',
    ),
    fail_on_revisit: bool = typer.Option(
        _DEFAULTS.fail_on_revisit,
        '--fail-on-revisit',
        help='Fail if an issue is re-encountered.',
    ),
    commit: bool = typer.Option(
        _DEFAULTS.commit,
        '--commit',
        help='Commit changes after completion.',
    ),
    commit_message: str = typer.Option(
        _DEFAULTS.commit_message,
        '--commit-message',
        help='Commit message for auto-commits.',
    ),
    continue_on_failure: bool = typer.Option(
        _DEFAULTS.continue_on_failure,
        '--continue-on-failure/--stop-on-failure',
        help='Continue workflow after a failing step.',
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
    args = SimpleNamespace(
        profile=profile,
        policy_mode=policy_mode,
        test_mode=test_mode,
        skip_sync=skip_sync,
        skip_maintenance=skip_maintenance,
        skip_policy=skip_policy,
        skip_tests=skip_tests,
        skip_docs=skip_docs,
        clean_artifacts=clean_artifacts,
        clean_var=clean_var,
        clean_tools=clean_tools,
        fail_on_revisit=fail_on_revisit,
        commit=commit,
        commit_message=commit_message,
        continue_on_failure=continue_on_failure,
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)

    policy_mode, test_mode, docs_enabled, maintenance_enabled, sync_enabled = _resolve_modes(args)
    return _run_cycle(
        args,
        policy_mode=policy_mode,
        test_mode=test_mode,
        docs_enabled=docs_enabled,
        maintenance_enabled=maintenance_enabled,
        sync_enabled=sync_enabled,
    )


# ============================================================================
# Helpers
# ============================================================================


def _utc_now() -> str:
    """Return utc now."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _utc_stamp() -> str:
    """Return utc stamp."""
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


def _safe_id(value: Optional[str]) -> str:
    """Return safe ID."""
    if not value:
        return 'autonomous'
    cleaned = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            cleaned.append(ch)
        else:
            cleaned.append('_')
    candidate = ''.join(cleaned).strip('_')
    return candidate or 'autonomous'


def _git_status() -> List[str]:
    """Return git status."""
    try:
        result = run_command(['git', 'status', '--porcelain'], capture_output=True)
    except OSError:
        return []
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def _should_step(skip: bool, default: bool) -> bool:
    """Return whether step."""
    return default and not skip


def _profile_defaults(profile: str) -> Dict[str, object]:
    """Return profile defaults."""
    if profile not in PROFILE_DEFAULTS:
        raise typer.BadParameter('profile must be daily, weekly, or full.')
    return PROFILE_DEFAULTS[profile]


def _build_policy_command(mode: str) -> List[str]:
    """Build policy command."""
    command = [sys.executable, 'scripts/run/run_policy.py']
    if mode == 'fast':
        command.append('--fast')
    elif mode == 'changed':
        command.append('--changed-only')
    return command


def _build_test_command(mode: str) -> Optional[List[str]]:
    """Build test command."""
    if mode == 'none':
        return None
    command = [sys.executable, 'scripts/run/run_tests.py']
    if mode == 'fast':
        command.append('--fast')
    return command


def _resolve_modes(
    args: SimpleNamespace,
) -> Tuple[str, str, bool, bool, bool]:
    """Resolve modes."""
    defaults = _profile_defaults(args.profile)
    policy_mode = args.policy_mode or defaults['policy_mode']
    test_mode = args.test_mode or defaults['test_mode']
    docs_enabled = bool(defaults['docs']) and not args.skip_docs
    maintenance_enabled = bool(defaults['maintenance']) and not args.skip_maintenance
    sync_enabled = bool(defaults['sync']) and not args.skip_sync
    if args.skip_tests:
        test_mode = 'none'
    if args.skip_policy:
        policy_mode = 'none'
    return str(policy_mode), str(test_mode), docs_enabled, maintenance_enabled, sync_enabled


def _emit_profile_settings(
    evidence: EvidenceSession,
    *,
    profile: str,
    policy_mode: str,
    test_mode: str,
    docs_enabled: bool,
    maintenance_enabled: bool,
    sync_enabled: bool,
    run_id: str,
) -> None:
    """Emit profile settings."""
    evidence.emit(f'profile={profile}')
    evidence.emit(f'policy_mode={policy_mode}')
    evidence.emit(f'test_mode={test_mode}')
    evidence.emit(f'docs_enabled={docs_enabled}')
    evidence.emit(f'maintenance_enabled={maintenance_enabled}')
    evidence.emit(f'sync_enabled={sync_enabled}')
    evidence.emit(f'run_id={run_id}')


def _run_step(
    name: str,
    command: List[str],
    *,
    env: dict,
    root: Path,
    evidence: EvidenceSession,
    steps: List[Dict[str, object]],
) -> int:
    """Run step."""
    step_start = _utc_now()
    evidence.emit(f'Running {name}...')
    code = evidence.run_command(command, env=env, cwd=root)
    step_end = _utc_now()
    steps.append(
        {
            'name': name,
            'command': list(command),
            'started_at': step_start,
            'finished_at': step_end,
            'exit_code': code,
        }
    )
    return code


def _run_step_list(
    step_defs: List[Dict[str, object]],
    *,
    env: dict,
    root: Path,
    evidence: EvidenceSession,
    steps: List[Dict[str, object]],
    continue_on_failure: bool,
) -> int:
    """Run step list."""
    exit_code = 0
    for step in step_defs:
        code = _run_step(
            step['name'],  # type: ignore[arg-type]
            step['command'],  # type: ignore[arg-type]
            env=env,
            root=root,
            evidence=evidence,
            steps=steps,
        )
        if code != 0:
            exit_code = code
            if not continue_on_failure:
                return exit_code
    return exit_code


def _run_phase(
    *,
    enabled: bool,
    runner: Callable[[], int],
    continue_on_failure: bool,
    exit_code: int,
) -> Tuple[int, bool]:
    """Run phase."""
    if not enabled:
        return exit_code, False
    code = runner()
    if code != 0:
        exit_code = code
        if not continue_on_failure:
            return exit_code, True
    return exit_code, False


def _execute_steps(
    args: SimpleNamespace,
    ctx: '_ExecutionContext',
) -> int:
    """Return execute steps."""
    exit_code = 0
    exit_code, stop = _run_phase(
        enabled=ctx.sync_enabled,
        runner=lambda: _run_step_list(
            _sync_steps(include_docs=ctx.docs_enabled),
            env=ctx.env,
            root=ctx.root,
            evidence=ctx.evidence,
            steps=ctx.steps,
            continue_on_failure=args.continue_on_failure,
        ),
        continue_on_failure=args.continue_on_failure,
        exit_code=exit_code,
    )
    if stop:
        return exit_code

    exit_code, stop = _run_phase(
        enabled=ctx.maintenance_enabled,
        runner=lambda: _run_step_list(
            _maintenance_steps(args.clean_artifacts, args.clean_var, args.clean_tools),
            env=ctx.env,
            root=ctx.root,
            evidence=ctx.evidence,
            steps=ctx.steps,
            continue_on_failure=args.continue_on_failure,
        ),
        continue_on_failure=args.continue_on_failure,
        exit_code=exit_code,
    )
    if stop:
        return exit_code

    exit_code, stop = _run_phase(
        enabled=ctx.policy_mode != 'none',
        runner=lambda: _run_step(
            'policy_gates',
            _build_policy_command(ctx.policy_mode),
            env=ctx.env,
            root=ctx.root,
            evidence=ctx.evidence,
            steps=ctx.steps,
        ),
        continue_on_failure=args.continue_on_failure,
        exit_code=exit_code,
    )
    if stop:
        return exit_code

    test_command = _build_test_command(ctx.test_mode)
    exit_code, stop = _run_phase(
        enabled=test_command is not None,
        runner=lambda: _run_step(
            'tests',
            test_command or [],
            env=ctx.env,
            root=ctx.root,
            evidence=ctx.evidence,
            steps=ctx.steps,
        ),
        continue_on_failure=args.continue_on_failure,
        exit_code=exit_code,
    )
    if stop:
        return exit_code

    exit_code, stop = _run_phase(
        enabled=ctx.docs_enabled,
        runner=lambda: _run_step(
            'docs',
            [sys.executable, 'scripts/run/run_docs.py'],
            env=ctx.env,
            root=ctx.root,
            evidence=ctx.evidence,
            steps=ctx.steps,
        ),
        continue_on_failure=args.continue_on_failure,
        exit_code=exit_code,
    )
    if stop:
        return exit_code

    if args.commit:
        code = _commit_changes(ctx.root, args.commit_message, ctx.evidence)
        if code != 0:
            exit_code = code
    summary_code = _summarize_assumptions(
        ctx.root,
        ctx.evidence,
        args.fail_on_revisit,
        env=ctx.env,
    )
    if summary_code != 0:
        exit_code = summary_code
    return exit_code


class _ExecutionContext(NamedTuple):
    """Execution context."""

    env: dict
    root: Path
    evidence: EvidenceSession
    steps: List[Dict[str, object]]
    policy_mode: str
    test_mode: str
    docs_enabled: bool
    maintenance_enabled: bool
    sync_enabled: bool


class _SummaryContext(NamedTuple):
    """Summary context."""

    run_id: str
    profile: str
    policy_mode: str
    test_mode: str
    docs_enabled: bool
    maintenance_enabled: bool
    sync_enabled: bool
    started_at: str
    finished_at: str
    steps: List[Dict[str, object]]
    git_before: List[str]
    git_after: List[str]


def _write_summary(evidence: EvidenceSession, ctx: _SummaryContext) -> Optional[Path]:
    """Write summary."""
    if not evidence.evidence_dir:
        return None
    summary_path = evidence.evidence_dir / 'autonomous-evolve.json'
    payload = {
        'run_id': ctx.run_id,
        'profile': ctx.profile,
        'policy_mode': ctx.policy_mode,
        'test_mode': ctx.test_mode,
        'docs_enabled': ctx.docs_enabled,
        'maintenance_enabled': ctx.maintenance_enabled,
        'sync_enabled': ctx.sync_enabled,
        'started_at': ctx.started_at,
        'finished_at': ctx.finished_at,
        'steps': ctx.steps,
        'git_status_before': ctx.git_before,
        'git_status_after': ctx.git_after,
    }
    with summary_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n')
    return summary_path


def _sync_steps(*, include_docs: bool) -> List[Dict[str, object]]:
    """Return sync steps."""
    steps = [
        {
            'name': 'mcp_gate_validate',
            'command': [
                sys.executable,
                '-m',
                'di_effect_tooling.mcp',
                'gate',
                '--profile',
                'agentic-memory',
                '--stage',
                'validate',
                '--strict',
                '--json',
            ],
        },
        {
            'name': 'harden_collaboration',
            'command': [
                sys.executable,
                'scripts/maintenance/harden_collaboration.py',
                '--apply',
                '--refresh-cli-metadata',
            ],
        },
        {
            'name': 'sync_tooling_lists',
            'command': [sys.executable, 'scripts/sync/sync_tooling_lists.py'],
        },
        {
            'name': 'sync_package_metadata',
            'command': [sys.executable, 'scripts/sync/sync_package_metadata.py'],
        },
        {
            'name': 'sync_package_metadata_policy',
            'command': [sys.executable, 'scripts/sync/sync_package_metadata_policy.py'],
        },
        {
            'name': 'sync_format_selection_guide',
            'command': [sys.executable, 'scripts/sync/sync_format_selection_guide.py'],
        },
        {
            'name': 'sync_package_build_targets',
            'command': [sys.executable, 'scripts/sync/sync_package_build_targets.py'],
        },
        {
            'name': 'generate_dev_requirements',
            'command': [sys.executable, 'scripts/generate/generate_dev_requirements.py'],
        },
        {
            'name': 'generate_optional_requirement_groups',
            'command': [sys.executable, 'scripts/generate/generate_optional_requirement_groups.py'],
        },
        {
            'name': 'generate_policy_appendix',
            'command': [sys.executable, 'scripts/generate/generate_policy_appendix.py'],
        },
        {
            'name': 'export_policy_registry_json',
            'command': [sys.executable, 'scripts/generate/export_policy_registry_json.py'],
        },
        {
            'name': 'run_compliance_report',
            'command': [sys.executable, 'scripts/run/run_compliance_report.py'],
        },
        {
            'name': 'format_migration_audit',
            'command': [sys.executable, 'scripts/maintenance/format_migration_audit.py'],
        },
        {
            'name': 'normalize_markdown_reference_breaks',
            'command': [
                sys.executable,
                'scripts/maintenance/normalize_markdown_reference_breaks.py',
            ],
        },
        {
            'name': 'style_opportunity_autopilot',
            'command': [
                sys.executable,
                '-m',
                'scripts.maintenance.style_opportunity_autopilot',
                '--apply',
            ],
        },
        {
            'name': 'auto_optimize_docs',
            'command': [
                sys.executable,
                '-m',
                'scripts.maintenance.auto_optimize_docs',
                '--apply',
                '--checks',
                '--workflow-skip-likec4',
                '--compare-cache',
            ],
        },
        {
            'name': 'fix_doc_format',
            'command': [
                sys.executable,
                'scripts/maintenance/fix_doc_format.py',
                '--include-archive',
            ],
        },
        {
            'name': 'normalize_line_endings',
            'command': [sys.executable, 'scripts/maintenance/normalize_line_endings.py'],
        },
        {
            'name': 'update_design_doc_counts',
            'command': [sys.executable, 'scripts/sync/update_design_doc_counts.py'],
        },
        {
            'name': 'tune_skill_opportunity_weights',
            'command': [sys.executable, 'scripts/maintenance/tune_skill_opportunity_weights.py'],
        },
        {
            'name': 'discover_skill_opportunities',
            'command': [sys.executable, 'scripts/maintenance/discover_skill_opportunities.py'],
        },
        {
            'name': 'discover_refactor_opportunities',
            'command': [sys.executable, 'scripts/maintenance/discover_refactor_opportunities.py'],
        },
        {
            'name': 'sync_skill_evolution_tasks',
            'command': [
                sys.executable,
                'scripts/maintenance/sync_skill_evolution_tasks.py',
                '--apply',
            ],
        },
        {
            'name': 'sync_refactor_opportunity_tasks',
            'command': [
                sys.executable,
                'scripts/maintenance/sync_refactor_opportunity_tasks.py',
                '--apply',
            ],
        },
    ]
    if include_docs:
        return steps
    return [step for step in steps if str(step.get('name', '')) not in SYNC_DOC_STEP_NAMES]


def _maintenance_steps(
    clean_artifacts: bool, include_var: bool, include_tools: bool
) -> List[Dict[str, object]]:
    """Return maintenance steps."""
    steps: List[Dict[str, object]] = [
        {
            'name': 'normalize_var_layout',
            'command': [sys.executable, 'scripts/maintenance/normalize_var_layout.py', '--apply'],
        },
        {
            'name': 'normalize_tools_state',
            'command': [sys.executable, 'scripts/maintenance/normalize_tools_state.py', '--apply'],
        },
    ]
    if clean_artifacts:
        command = [sys.executable, 'scripts/maintenance/clean_artifacts.py', '--apply']
        if include_var:
            command.append('--include-var')
        if include_tools:
            command.append('--include-tools')
        steps.append({'name': 'clean_artifacts', 'command': command})
    return steps


def _commit_changes(root: Path, message: str, evidence: EvidenceSession) -> int:
    """Return commit changes."""
    status = _git_status()
    if not status:
        evidence.emit('No changes detected; skipping commit.')
        return 0
    evidence.emit('Creating commit for autonomous changes...')
    code = evidence.run_command(['git', 'add', '-A'], env=os.environ, cwd=root)
    if code != 0:
        return code
    return evidence.run_command(['git', 'commit', '-m', message], env=os.environ, cwd=root)


def _summarize_assumptions(
    root: Path,
    evidence: EvidenceSession,
    fail_on_revisit: bool,
    *,
    env: dict,
) -> int:
    """Return summarize assumptions."""
    if not evidence.evidence_dir:
        return 0
    output_path = evidence.evidence_dir / 'assumptions-summary.txt'
    command = [
        sys.executable,
        'scripts/maintenance/summarize_assumptions.py',
        '--path',
        str(evidence.evidence_dir),
        '--output',
        str(output_path),
    ]
    if fail_on_revisit:
        command.append('--fail-on-revisit')
    return evidence.run_command(command, env=env, cwd=root)


def _run_cycle(
    args: SimpleNamespace,
    *,
    policy_mode: str,
    test_mode: str,
    docs_enabled: bool,
    maintenance_enabled: bool,
    sync_enabled: bool,
) -> int:
    """Run cycle."""
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='autonomous-evolve.log',
        metadata={
            'tool': 'autonomous_evolve',
            'profile': args.profile,
            'policy_mode': policy_mode,
            'test_mode': test_mode,
            'docs': docs_enabled,
            'maintenance': maintenance_enabled,
            'sync': sync_enabled,
            'commit': args.commit,
        },
    )

    run_id = _safe_id(args.evidence_tag or _utc_stamp())
    if args.evidence_tag is None and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='evidence tag not provided',
            decision='use auto-generated timestamp tag',
            alternatives=['explicit --evidence-tag'],
            reason='ensure evidence is grouped without user input',
        )
    if args.verbose_output:
        _emit_profile_settings(
            evidence,
            profile=args.profile,
            policy_mode=policy_mode,
            test_mode=test_mode,
            docs_enabled=docs_enabled,
            maintenance_enabled=maintenance_enabled,
            sync_enabled=sync_enabled,
            run_id=run_id,
        )

    env = apply_pythonpath()
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')

    steps: List[Dict[str, object]] = []
    started_at = _utc_now()
    exit_code = 0
    git_before = _git_status()

    try:
        exec_ctx = _ExecutionContext(
            env=env,
            root=root,
            evidence=evidence,
            steps=steps,
            policy_mode=policy_mode,
            test_mode=test_mode,
            docs_enabled=docs_enabled,
            maintenance_enabled=maintenance_enabled,
            sync_enabled=sync_enabled,
        )
        return _execute_steps(args, exec_ctx)
    finally:
        finished_at = _utc_now()
        git_after = _git_status()
        summary_ctx = _SummaryContext(
            run_id=run_id,
            profile=args.profile,
            policy_mode=policy_mode,
            test_mode=test_mode,
            docs_enabled=docs_enabled,
            maintenance_enabled=maintenance_enabled,
            sync_enabled=sync_enabled,
            started_at=started_at,
            finished_at=finished_at,
            steps=steps,
            git_before=git_before,
            git_after=git_after,
        )
        summary_path = _write_summary(evidence, summary_ctx)
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'autonomous_evolve',
            extra={
                'status': status,
                'exit_code': exit_code,
                'profile': args.profile,
                'summary': str(summary_path) if summary_path else None,
            },
        )
        evidence.close(status=status, exit_code=exit_code)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
