"""Run a single-agent, role-based autonomy cycle with structured artifacts."""

# ============================================================================
# Imports
# ============================================================================

import json
import sqlite3
import sys
import time
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.opportunity_learning_runtime as learning_tune_bundle
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_snapshot
from di_effect_stdlib.config.loaders.files import append_jsonl_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.artifact_io import load_artifact_mapping
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_ARTIFACTS_ROOT
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_DECISION_SPECS_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_EVENTS_JSONL
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_LATEST_CYCLE_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_MEMORY_LOG_JSONL
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_VERIFY_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_ABSTRACTION_RECOMMENDATIONS_JSON
from di_effect_tooling.repo.opportunity_defaults import (
    REFACTOR_ABSTRACTION_RECOMMENDATIONS_MARKDOWN,
)
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_GRAPH_INDEX_JSON
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_schedule_health import format_skill_discovery_suffix
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from scripts.maintenance import refactor_opportunity_scoring as opportunity_scoring
from scripts.maintenance import run_diff_validation as diff_validation

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_RUN_SINGLE_AGENT_ORCHESTRATOR_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/run_single_agent_orchestrator.toml')
_PROFILE_PKGDATA_REL = (
    'pkgdata',
    'profiles',
    'automation',
    'run_single_agent_orchestrator.toml',
)

_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)

VALID_PROFILES = {'daily', 'weekly', 'full'}
VALID_VERIFY_MODES = {'fast', 'full'}
VALID_EXECUTOR_MODES = {'full', 'scheduled'}
VALID_STAGES = {'full', 'scout', 'architect', 'executor', 'verifier', 'governor', 'curator'}
ROLE_SEQUENCE = ('scout', 'architect', 'executor', 'verifier', 'governor', 'curator')
MAX_OUTPUT_CHARS = 4000

_DEFAULTS = SimpleNamespace(
    profile=str(_PROFILE['defaults']['profile']),
    stage=str(_PROFILE['defaults']['stage']),
    verify_mode=str(_PROFILE['defaults']['verify_mode']),
    executor_mode=str(_PROFILE['defaults']['executor_mode']),
    artifact_root=str(_PROFILE['defaults']['artifact_root'] or AUTONOMY_ARTIFACTS_ROOT),
    decision_specs_path=str(
        _PROFILE['defaults']['decision_specs_path'] or AUTONOMY_DECISION_SPECS_JSON
    ),
    verify_report_path=str(
        _PROFILE['defaults']['verify_report_path'] or AUTONOMY_VERIFY_REPORT_JSON
    ),
    cycle_report_path=str(_PROFILE['defaults']['cycle_report_path'] or AUTONOMY_LATEST_CYCLE_JSON),
    events_log_path=str(_PROFILE['defaults']['events_log_path'] or AUTONOMY_EVENTS_JSONL),
    memory_db_path=str(_PROFILE['defaults']['memory_db_path']),
    memory_log_path=str(_PROFILE['defaults']['memory_log_path'] or AUTONOMY_MEMORY_LOG_JSONL),
    max_decisions=int(_PROFILE['defaults']['max_decisions']),
    max_changed_files=int(_PROFILE['defaults']['max_changed_files']),
    max_added_lines=int(_PROFILE['defaults']['max_added_lines']),
    max_removed_lines=int(_PROFILE['defaults']['max_removed_lines']),
    failure_budget=int(_PROFILE['defaults']['failure_budget']),
    require_decision_spec_coverage=bool(_PROFILE['defaults']['require_decision_spec_coverage']),
    auto_rollback_on_governor_failure=bool(
        _PROFILE['defaults']['auto_rollback_on_governor_failure']
    ),
    rollback_command_timeout_seconds=int(_PROFILE['defaults']['rollback_command_timeout_seconds']),
    enable_opportunity_discovery=bool(_PROFILE['defaults']['enable_opportunity_discovery']),
    disable_scout_role=bool(_PROFILE['defaults']['disable_scout_role']),
    disable_curator_role=bool(_PROFILE['defaults']['disable_curator_role']),
    continue_on_failure=bool(_PROFILE['defaults']['continue_on_failure']),
    commit=bool(_PROFILE['defaults']['commit']),
    commit_message=str(_PROFILE['defaults']['commit_message']),
    commit_retries=int(_PROFILE['defaults']['commit_retries']),
    commit_no_verify_fallback=bool(_PROFILE['defaults']['commit_no_verify_fallback']),
    dry_run=bool(_PROFILE['defaults']['dry_run']),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run a single-agent role pipeline.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    profile: str = typer.Option(
        _DEFAULTS.profile,
        '--profile',
        help='Autonomy profile: daily, weekly, or full.',
    ),
    stage: str = typer.Option(
        _DEFAULTS.stage,
        '--stage',
        help='Execution stage: full|scout|architect|executor|verifier|governor|curator.',
    ),
    verify_mode: str = typer.Option(
        _DEFAULTS.verify_mode,
        '--verify-mode',
        help='Verification mode: fast|full.',
    ),
    executor_mode: str = typer.Option(
        _DEFAULTS.executor_mode,
        '--executor-mode',
        help='Executor mode: full|scheduled.',
    ),
    artifact_root: str = typer.Option(
        _DEFAULTS.artifact_root,
        '--artifact-root',
        help='Artifact root directory for autonomy outputs.',
    ),
    decision_specs_path: str = typer.Option(
        _DEFAULTS.decision_specs_path,
        '--decision-specs-path',
        help='Decision spec JSON output path.',
    ),
    verify_report_path: str = typer.Option(
        _DEFAULTS.verify_report_path,
        '--verify-report-path',
        help='Verification report JSON output path.',
    ),
    cycle_report_path: str = typer.Option(
        _DEFAULTS.cycle_report_path,
        '--cycle-report-path',
        help='Cycle report JSON output path.',
    ),
    events_log_path: str = typer.Option(
        _DEFAULTS.events_log_path,
        '--events-log-path',
        help='Cycle event JSONL output path.',
    ),
    memory_db_path: str = typer.Option(
        _DEFAULTS.memory_db_path,
        '--memory-db-path',
        help='SQLite memory database path.',
    ),
    memory_log_path: str = typer.Option(
        _DEFAULTS.memory_log_path,
        '--memory-log-path',
        help='Memory JSONL output path.',
    ),
    max_decisions: int = typer.Option(
        _DEFAULTS.max_decisions,
        '--max-decisions',
        min=1,
        help='Maximum decision specs generated during architect stage.',
    ),
    max_changed_files: int = typer.Option(
        _DEFAULTS.max_changed_files,
        '--max-changed-files',
        min=1,
        help='Governor hard limit for changed files after cycle.',
    ),
    max_added_lines: int = typer.Option(
        _DEFAULTS.max_added_lines,
        '--max-added-lines',
        min=0,
        help='Governor hard limit for added lines introduced during this cycle.',
    ),
    max_removed_lines: int = typer.Option(
        _DEFAULTS.max_removed_lines,
        '--max-removed-lines',
        min=0,
        help='Governor hard limit for removed lines introduced during this cycle.',
    ),
    failure_budget: int = typer.Option(
        _DEFAULTS.failure_budget,
        '--failure-budget',
        min=0,
        help='Maximum number of failed roles allowed before cycle is marked failed.',
    ),
    require_decision_spec_coverage: bool = typer.Option(
        _DEFAULTS.require_decision_spec_coverage,
        '--require-decision-spec-coverage/--no-require-decision-spec-coverage',
        help='Require new changed files to be covered by architect decision specs.',
    ),
    auto_rollback_on_governor_failure: bool = typer.Option(
        _DEFAULTS.auto_rollback_on_governor_failure,
        '--auto-rollback-on-governor-failure/--no-auto-rollback-on-governor-failure',
        help='Apply reverse rollback patch automatically when governor fails.',
    ),
    rollback_command_timeout_seconds: int = typer.Option(
        _DEFAULTS.rollback_command_timeout_seconds,
        '--rollback-command-timeout-seconds',
        min=1,
        help='Timeout seconds for rollback command when auto rollback is enabled.',
    ),
    enable_opportunity_discovery: bool = typer.Option(
        _DEFAULTS.enable_opportunity_discovery,
        '--enable-opportunity-discovery/--disable-opportunity-discovery',
        help='Enable scout-stage discovery commands for refactor/skill opportunities.',
    ),
    disable_scout_role: bool = typer.Option(
        _DEFAULTS.disable_scout_role,
        '--disable-scout-role/--enable-scout-role',
        help='Skip scout role during full stage (for externalized discovery lane).',
    ),
    disable_curator_role: bool = typer.Option(
        _DEFAULTS.disable_curator_role,
        '--disable-curator-role/--enable-curator-role',
        help='Skip curator role during full stage (for externalized learning lane).',
    ),
    continue_on_failure: bool = typer.Option(
        _DEFAULTS.continue_on_failure,
        '--continue-on-failure/--stop-on-failure',
        help='Continue remaining stages when one role fails.',
    ),
    commit: bool = typer.Option(
        _DEFAULTS.commit,
        '--commit',
        help='Forward commit option to autonomous evolve executor stage.',
    ),
    commit_message: str = typer.Option(
        _DEFAULTS.commit_message,
        '--commit-message',
        help='Commit message for executor when --commit is set.',
    ),
    commit_retries: int = typer.Option(
        _DEFAULTS.commit_retries,
        '--commit-retries',
        min=0,
        help='Commit retry count forwarded to autonomous evolve.',
    ),
    commit_no_verify_fallback: bool = typer.Option(
        _DEFAULTS.commit_no_verify_fallback,
        '--commit-no-verify-fallback/--no-commit-no-verify-fallback',
        help='Forward no-verify fallback behavior to autonomous evolve.',
    ),
    dry_run: bool = typer.Option(
        _DEFAULTS.dry_run,
        '--dry-run',
        help='Print commands without executing external commands.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run a role-based autonomy cycle."""
    args = prepare_cli_args(
        ctx,
        profile=profile,
        stage=stage,
        verify_mode=verify_mode,
        executor_mode=executor_mode,
        artifact_root=artifact_root,
        decision_specs_path=decision_specs_path,
        verify_report_path=verify_report_path,
        cycle_report_path=cycle_report_path,
        events_log_path=events_log_path,
        memory_db_path=memory_db_path,
        memory_log_path=memory_log_path,
        max_decisions=max_decisions,
        max_changed_files=max_changed_files,
        max_added_lines=max_added_lines,
        max_removed_lines=max_removed_lines,
        failure_budget=failure_budget,
        require_decision_spec_coverage=require_decision_spec_coverage,
        auto_rollback_on_governor_failure=auto_rollback_on_governor_failure,
        rollback_command_timeout_seconds=rollback_command_timeout_seconds,
        enable_opportunity_discovery=enable_opportunity_discovery,
        disable_scout_role=disable_scout_role,
        disable_curator_role=disable_curator_role,
        continue_on_failure=continue_on_failure,
        commit=commit,
        commit_message=commit_message,
        commit_retries=commit_retries,
        commit_no_verify_fallback=commit_no_verify_fallback,
        dry_run=dry_run,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    _validate_args(args)
    return _run_cycle(args)


# ============================================================================
# Helpers
# ============================================================================


def _validate_args(args: SimpleNamespace) -> None:
    """Validate CLI arguments."""
    profile = str(args.profile).strip().lower()
    if profile not in VALID_PROFILES:
        raise typer.BadParameter('profile must be daily, weekly, or full.')
    stage = str(args.stage).strip().lower()
    if stage not in VALID_STAGES:
        raise typer.BadParameter(
            'stage must be one of full, scout, architect, executor, verifier, governor, curator.'
        )
    verify_mode = str(args.verify_mode).strip().lower()
    if verify_mode not in VALID_VERIFY_MODES:
        raise typer.BadParameter('verify-mode must be fast or full.')
    executor_mode = str(getattr(args, 'executor_mode', 'full')).strip().lower()
    if executor_mode not in VALID_EXECUTOR_MODES:
        raise typer.BadParameter('executor-mode must be full or scheduled.')


def _run_cycle(args: SimpleNamespace) -> int:
    """Run the role sequence and emit structured outputs."""
    root = repo_root()
    start_ts = _utc_now()
    cycle_id = 'single_agent_{0}'.format(_utc_compact())
    baseline_changed = _git_status_paths(root)
    baseline_diff_stats = _git_diff_numstat(root)
    selected_roles = _resolve_roles(
        str(args.stage).strip().lower(),
        executor_mode=str(getattr(args, 'executor_mode', 'full')).strip().lower(),
        disable_scout_role=bool(getattr(args, 'disable_scout_role', False)),
        disable_curator_role=bool(getattr(args, 'disable_curator_role', False)),
    )
    artifact_root = resolve_repo_path(root, args.artifact_root)
    artifact_root.mkdir(parents=True, exist_ok=True)
    decision_specs_path = resolve_repo_path(root, args.decision_specs_path)
    verify_report_path = resolve_repo_path(root, args.verify_report_path)
    cycle_report_path = resolve_repo_path(root, args.cycle_report_path)
    events_log_path = resolve_repo_path(root, args.events_log_path)
    memory_db_path = resolve_repo_path(root, args.memory_db_path)
    memory_log_path = resolve_repo_path(root, args.memory_log_path)

    context = {
        'root': root,
        'profile': str(args.profile).strip().lower(),
        'verify_mode': str(args.verify_mode).strip().lower(),
        'executor_mode': str(getattr(args, 'executor_mode', 'full')).strip().lower(),
        'artifact_root': artifact_root,
        'decision_specs_path': decision_specs_path,
        'verify_report_path': verify_report_path,
        'memory_db_path': memory_db_path,
        'memory_log_path': memory_log_path,
        'max_decisions': int(args.max_decisions),
        'max_changed_files': int(args.max_changed_files),
        'max_added_lines': int(args.max_added_lines),
        'max_removed_lines': int(args.max_removed_lines),
        'failure_budget': int(args.failure_budget),
        'require_decision_spec_coverage': bool(args.require_decision_spec_coverage),
        'auto_rollback_on_governor_failure': bool(args.auto_rollback_on_governor_failure),
        'rollback_command_timeout_seconds': int(args.rollback_command_timeout_seconds),
        'enable_opportunity_discovery': bool(getattr(args, 'enable_opportunity_discovery', True)),
        'disable_scout_role': bool(getattr(args, 'disable_scout_role', False)),
        'disable_curator_role': bool(getattr(args, 'disable_curator_role', False)),
        'continue_on_failure': bool(args.continue_on_failure),
        'commit': bool(args.commit),
        'commit_message': str(args.commit_message),
        'commit_retries': int(args.commit_retries),
        'commit_no_verify_fallback': bool(args.commit_no_verify_fallback),
        'dry_run': bool(args.dry_run),
        'baseline_changed': baseline_changed,
        'baseline_diff_stats': baseline_diff_stats,
        'verifier_exit_code': 0,
        'verifier_status': 'not_run',
    }
    role_records: List[Dict[str, object]] = []
    exit_code = 0
    for role in selected_roles:
        started = time.time()
        handler = _ROLE_HANDLERS[role]
        record = handler(context)
        duration = round(time.time() - started, 3)
        record['duration_seconds'] = duration
        role_records.append(record)
        emit_line(
            f'Role {role}: status={record.get("status", "unknown")} '
            f'exit_code={int(record.get("exit_code", 0))} duration={duration}s'
            f'{format_skill_discovery_suffix(record.get("skill_discovery"))}'
        )
        if int(record.get('exit_code', 0)) == 0:
            continue
        if exit_code == 0:
            exit_code = int(record.get('exit_code', 0))
        if not bool(args.continue_on_failure):
            break

    final_changed = _git_status_paths(root)
    failed_roles = len([item for item in role_records if int(item.get('exit_code', 0)) != 0])
    failure_budget = int(context['failure_budget'])
    budget_failure = failed_roles > failure_budget
    exit_code = 8 if budget_failure and exit_code == 0 else exit_code
    skill_discovery = learning_tune_bundle.load_skill_discovery_health(root=root)
    report = {
        'cycle_id': cycle_id,
        'started_at': start_ts,
        'finished_at': _utc_now(),
        'profile': context['profile'],
        'stage': str(args.stage).strip().lower(),
        'verify_mode': context['verify_mode'],
        'executor_mode': context['executor_mode'],
        'roles': role_records,
        'baseline_changed_files': baseline_changed,
        'final_changed_files': final_changed,
        'summary': {
            'selected_roles': selected_roles,
            'failed_roles': failed_roles,
            'failure_budget': failure_budget,
            'failure_budget_exceeded': budget_failure,
            'status': 'ok' if exit_code == 0 else 'failed',
            'exit_code': exit_code,
            'skill_discovery': skill_discovery,
        },
    }
    write_json_mapping(cycle_report_path, report, ensure_parent=True)
    append_jsonl_mapping(events_log_path, report, ensure_parent=True)
    _record_memory_summary(
        memory_db_path=memory_db_path, memory_log_path=memory_log_path, report=report
    )
    emit_line(
        f'Single-agent cycle report: {cycle_report_path}'
        f'{format_skill_discovery_suffix(skill_discovery)}'
    )
    return exit_code


def _resolve_roles(
    stage: str,
    *,
    executor_mode: str = 'full',
    disable_scout_role: bool = False,
    disable_curator_role: bool = False,
) -> List[str]:
    """Resolve execution role list from stage selector."""
    if stage == 'full':
        roles = list(ROLE_SEQUENCE)
        if str(executor_mode).strip().lower() == 'scheduled' or bool(disable_curator_role):
            roles = [role for role in roles if role != 'curator']
        if bool(disable_scout_role):
            roles = [role for role in roles if role != 'scout']
        return roles
    return [stage]


def _role_scout(context: Dict[str, object]) -> Dict[str, object]:
    """Discover opportunities and write scout artifact references."""
    root = context['root']
    skill_discovery = learning_tune_bundle.load_skill_discovery_health(root=root)
    artifacts = {
        'refactor_opportunities': REFACTOR_OPPORTUNITIES_JSON,
        'refactor_graph_index': REFACTOR_GRAPH_INDEX_JSON,
        'abstraction_recommendations_json': REFACTOR_ABSTRACTION_RECOMMENDATIONS_JSON,
        'abstraction_recommendations_markdown': REFACTOR_ABSTRACTION_RECOMMENDATIONS_MARKDOWN,
        'skill_opportunities': SKILLS_OPPORTUNITIES_JSON,
    }
    if not bool(context.get('enable_opportunity_discovery', True)):
        return {
            'role': 'scout',
            'status': 'ok',
            'exit_code': 0,
            'mode': 'artifacts_reuse',
            'commands': [],
            'artifacts': artifacts,
            'skill_discovery': skill_discovery,
        }

    commands = [
        [sys.executable, '-m', 'scripts.maintenance.discover_refactor_opportunities'],
        [sys.executable, '-m', 'scripts.maintenance.build_repo_graph_index'],
        [sys.executable, '-m', 'scripts.maintenance.generate_abstraction_recommendations'],
        [sys.executable, '-m', 'scripts.maintenance.discover_skill_opportunities'],
    ]
    results = _run_commands(commands=commands, root=root, dry_run=bool(context['dry_run']))
    exit_code = _first_failure(results)
    return {
        'role': 'scout',
        'status': 'ok' if exit_code == 0 else 'failed',
        'exit_code': exit_code,
        'mode': 'discovery',
        'commands': results,
        'artifacts': artifacts,
        'skill_discovery': skill_discovery,
    }


def _role_architect(context: Dict[str, object]) -> Dict[str, object]:
    """Create decision specs from discovered opportunities."""
    root = context['root']
    max_decisions = int(context['max_decisions'])
    decision_specs_path = context['decision_specs_path']
    specs, source_counts = _build_decision_specs(root=root, max_decisions=max_decisions)
    write_json_mapping(
        decision_specs_path,
        {'generated_at': _utc_now(), 'items': specs, 'sources': source_counts},
        ensure_parent=True,
    )
    return {
        'role': 'architect',
        'status': 'ok',
        'exit_code': 0,
        'decision_count': len(specs),
        'sources': source_counts,
        'artifact': str(decision_specs_path),
    }


def _role_executor(context: Dict[str, object]) -> Dict[str, object]:
    """Run autonomous evolve as the execution role."""
    root = context['root']
    command = _build_executor_command(context)
    result = _run_commands(commands=[command], root=root, dry_run=bool(context['dry_run']))[0]
    return {
        'role': 'executor',
        'status': 'ok' if int(result['exit_code']) == 0 else 'failed',
        'exit_code': int(result['exit_code']),
        'command': result,
    }


def _build_executor_command(context: Dict[str, object]) -> List[str]:
    """Build autonomous_evolve command for executor role."""
    command = [
        sys.executable,
        '-m',
        'scripts.maintenance.autonomous_evolve',
        '--profile',
        str(context['profile']),
        '--continue-on-failure',
    ]
    executor_mode = str(context.get('executor_mode') or 'full').strip().lower()
    if executor_mode == 'scheduled':
        command.extend(
            [
                '--skip-sync',
                '--skip-maintenance',
                '--skip-docs',
                '--skip-policy',
                '--skip-tests',
            ]
        )
    if bool(context['commit']):
        command.extend(
            [
                '--commit',
                '--commit-message',
                str(context['commit_message']),
                '--commit-retries',
                str(int(context['commit_retries'])),
            ]
        )
        if bool(context['commit_no_verify_fallback']):
            command.append('--commit-no-verify-fallback')
        else:
            command.append('--no-commit-no-verify-fallback')
    return command


def _role_verifier(context: Dict[str, object]) -> Dict[str, object]:
    """Run cross-platform CI verification gate and persist a verifier report."""
    root = context['root']
    verify_report_path = context['verify_report_path']
    skip_ci_pipeline = str(context.get('executor_mode') or '').strip().lower() == 'scheduled'
    diff_validation_report = str(diff_validation._DEFAULTS.report_path)
    diff_command = [
        sys.executable,
        '-m',
        'scripts.maintenance.run_diff_validation',
        '--run-policy',
        '--run-tests',
        '--changed-only',
    ]
    if skip_ci_pipeline:
        manifest_path = _write_verifier_changed_files_manifest(context)
        diff_command.extend(['--tests-changed-files-manifest', str(manifest_path)])
    if str(context['verify_mode']) == 'fast':
        diff_command.append('--tests-fast')
    else:
        diff_command.append('--tests-full')
    ci_command = [
        sys.executable,
        '-m',
        'scripts.run.run_ci_pipeline',
        '--mode',
        str(context['verify_mode']),
        '--skip-policy',
        '--skip-tests',
    ]
    commands = [diff_command]
    if not skip_ci_pipeline:
        commands.append(ci_command)
    results = _run_commands(commands=commands, root=root, dry_run=bool(context['dry_run']))
    exit_code = _first_failure(results)
    payload = {
        'generated_at': _utc_now(),
        'mode': str(context['verify_mode']),
        'exit_code': int(exit_code),
        'status': 'ok' if int(exit_code) == 0 else 'failed',
        'command': results[0] if results else {},
        'commands': results,
        'ci_pipeline_skipped': bool(skip_ci_pipeline),
        'tests_changed_files_manifest': str(context.get('verifier_changed_files_manifest') or ''),
        'tests_changed_files_count': int(context.get('verifier_changed_files_count') or 0),
        'diff_validation_report': diff_validation_report,
    }
    write_json_mapping(verify_report_path, payload, ensure_parent=True)
    context['verifier_exit_code'] = int(exit_code)
    context['verifier_status'] = payload['status']
    return {
        'role': 'verifier',
        'status': payload['status'],
        'exit_code': int(exit_code),
        'artifact': str(verify_report_path),
    }


def _write_verifier_changed_files_manifest(context: Dict[str, object]) -> Path:
    """Write manifest for files changed during this cycle."""
    root = Path(context['root'])
    verify_report_path = Path(context['verify_report_path'])
    artifact_root_raw = context.get('artifact_root')
    artifact_root = (
        Path(artifact_root_raw)
        if isinstance(artifact_root_raw, Path)
        else verify_report_path.parent
    )
    baseline_changed = list(context.get('baseline_changed') or [])
    baseline_diff_stats = context.get('baseline_diff_stats')
    if not isinstance(baseline_diff_stats, dict):
        baseline_diff_stats = {}
    current_changed = _git_status_paths(root)
    current_diff_stats = _git_diff_numstat(root)
    delta_paths = _collect_cycle_delta_paths(
        baseline_changed=baseline_changed,
        baseline_diff_stats=baseline_diff_stats,
        current_changed=current_changed,
        current_diff_stats=current_diff_stats,
    )
    manifest_path = artifact_root / 'verifier_changed_files_manifest.txt'
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    payload = '\n'.join(delta_paths)
    if payload:
        payload += '\n'
    write_text(manifest_path, payload, encoding='utf-8')
    context['verifier_changed_files_manifest'] = manifest_path
    context['verifier_changed_files_count'] = len(delta_paths)
    context['verifier_changed_files'] = delta_paths
    return manifest_path


def _collect_cycle_delta_paths(
    *,
    baseline_changed: Sequence[str],
    baseline_diff_stats: Dict[str, Dict[str, int]],
    current_changed: Sequence[str],
    current_diff_stats: Dict[str, Dict[str, int]],
) -> List[str]:
    """Collect files with positive delta vs cycle baseline."""
    normalized_baseline = {
        str(path or '').replace('\\', '/').strip() for path in baseline_changed if str(path).strip()
    }
    normalized_current = {
        str(path or '').replace('\\', '/').strip() for path in current_changed if str(path).strip()
    }
    delta = {path for path in normalized_current if path not in normalized_baseline}
    all_keys = set(baseline_diff_stats).union(set(current_diff_stats))
    for raw_path in all_keys:
        path = str(raw_path or '').replace('\\', '/').strip()
        if not path:
            continue
        baseline_row = baseline_diff_stats.get(raw_path, {})
        current_row = current_diff_stats.get(raw_path, {})
        baseline_added = int(baseline_row.get('added', 0))
        baseline_removed = int(baseline_row.get('removed', 0))
        current_added = int(current_row.get('added', 0))
        current_removed = int(current_row.get('removed', 0))
        if current_added > baseline_added or current_removed > baseline_removed:
            delta.add(path)
    return sorted(delta)


def _role_governor(context: Dict[str, object]) -> Dict[str, object]:
    """Evaluate run risk budget and emit rollback artifact."""
    root = context['root']
    baseline_changed = list(context['baseline_changed'])
    baseline_diff_stats = context.get('baseline_diff_stats')
    if not isinstance(baseline_diff_stats, dict):
        baseline_diff_stats = {}
    after_changed = _git_status_paths(root)
    after_diff_stats = _git_diff_numstat(root)
    added = sorted(set(after_changed).difference(set(baseline_changed)))
    changed_count = len(after_changed)
    max_changed = int(context['max_changed_files'])
    max_added = int(context['max_added_lines'])
    max_removed = int(context['max_removed_lines'])
    delta_stats = _diff_numstat_delta(
        baseline=baseline_diff_stats,
        after=after_diff_stats,
    )
    added_lines = int(delta_stats.get('added_lines', 0))
    removed_lines = int(delta_stats.get('removed_lines', 0))
    decision_spec_path = Path(str(context['decision_specs_path']))
    coverage_required = bool(context['require_decision_spec_coverage'])
    coverage_result = _decision_spec_coverage(
        decision_specs_path=decision_spec_path,
        changed_files=added,
    )
    rollback_patch = Path(context['artifact_root']) / 'rollback.patch'
    patch_result = run_command(
        ['git', 'diff', '--binary'],
        cwd=root,
        check=False,
        capture_output=True,
    )
    patch_text = patch_result.stdout or ''
    if patch_text:
        rollback_patch.parent.mkdir(parents=True, exist_ok=True)
        write_text(rollback_patch, patch_text, encoding='utf-8')
    status = 'ok'
    exit_code = 0
    reasons: List[str] = []
    if int(context['verifier_exit_code']) != 0:
        status = 'failed'
        exit_code = int(context['verifier_exit_code'])
        reasons.append('verifier_failed')
    if changed_count > max_changed:
        status = 'failed'
        if exit_code == 0:
            exit_code = 3
        reasons.append('changed_file_budget_exceeded')
    if added_lines > max_added:
        status = 'failed'
        if exit_code == 0:
            exit_code = 4
        reasons.append('added_line_budget_exceeded')
    if removed_lines > max_removed:
        status = 'failed'
        if exit_code == 0:
            exit_code = 5
        reasons.append('removed_line_budget_exceeded')
    if coverage_required and not bool(coverage_result.get('ok', False)):
        status = 'failed'
        if exit_code == 0:
            exit_code = 6
        reasons.append('decision_spec_coverage_missing')
    rollback = {'attempted': False, 'ok': True, 'exit_code': 0, 'stderr': ''}
    if (
        status == 'failed'
        and bool(context.get('auto_rollback_on_governor_failure'))
        and rollback_patch.exists()
        and not bool(context.get('dry_run', False))
    ):
        rollback = _apply_rollback_patch(
            root=root,
            rollback_patch=rollback_patch,
            timeout_seconds=int(context.get('rollback_command_timeout_seconds', 30)),
        )
        if not bool(rollback.get('ok', False)):
            reasons.append('auto_rollback_failed')
    return {
        'role': 'governor',
        'status': status,
        'exit_code': exit_code,
        'reasons': reasons,
        'changed_files': changed_count,
        'max_changed_files': max_changed,
        'added_lines': added_lines,
        'removed_lines': removed_lines,
        'max_added_lines': max_added,
        'max_removed_lines': max_removed,
        'decision_spec_coverage': coverage_result,
        'new_changed_files': added,
        'rollback_patch': str(rollback_patch),
        'rollback': rollback,
    }


def _role_curator(context: Dict[str, object]) -> Dict[str, object]:
    """Run learning/tuning sync tasks and persist compact memory artifacts."""
    root = context['root']
    commands = [
        learning_tune_bundle.build_bundle_command(profile='unattended', fail_fast=False),
        [sys.executable, '-m', 'scripts.maintenance.maintain_autonomy_memory'],
    ]
    results = _run_commands(commands=commands, root=root, dry_run=bool(context['dry_run']))
    exit_code = _first_failure(results)
    return {
        'role': 'curator',
        'status': 'ok' if exit_code == 0 else 'failed',
        'exit_code': exit_code,
        'commands': results,
        'skill_discovery': learning_tune_bundle.load_skill_discovery_health(root=root),
    }


_ROLE_HANDLERS = {
    'scout': _role_scout,
    'architect': _role_architect,
    'executor': _role_executor,
    'verifier': _role_verifier,
    'governor': _role_governor,
    'curator': _role_curator,
}


def _build_decision_specs(
    *, root: Path, max_decisions: int
) -> Tuple[List[Dict[str, object]], Dict[str, int]]:
    """Build a unified decision-spec backlog from refactor + skill opportunities."""
    specs: List[Dict[str, object]] = []
    source_counts = {'refactor': 0, 'skills': 0}
    refactor = load_artifact_mapping(root / REFACTOR_OPPORTUNITIES_JSON)
    skill = load_artifact_mapping(root / SKILLS_OPPORTUNITIES_JSON)
    ref_rows = refactor.get('opportunities')
    if isinstance(ref_rows, list):
        for item in ref_rows:
            if not isinstance(item, dict):
                continue
            specs.append(
                {
                    'id': str(item.get('id') or ''),
                    'source': 'refactor',
                    'score': int(item.get('score') or 0),
                    'domain': str(item.get('domain') or ''),
                    'goal': str(item.get('goal') or ''),
                    'action': str(item.get('action') or ''),
                    'risk_budget': str(item.get('risk_budget') or ''),
                    'confidence': str(item.get('confidence') or 'low'),
                    'files': _decision_spec_rows(item.get('files')),
                    'acceptance': _decision_spec_rows(item.get('acceptance')),
                    **opportunity_scoring.opportunity_task_kernel_metadata_snapshot(item),
                }
            )
            source_counts['refactor'] += 1
    skill_rows = skill.get('opportunities')
    if isinstance(skill_rows, list):
        for item in skill_rows:
            if not isinstance(item, dict):
                continue
            specs.append(
                {
                    'id': str(item.get('id') or ''),
                    'source': 'skills',
                    'score': int(item.get('score') or 0),
                    'domain': str(item.get('domain') or ''),
                    'goal': str(item.get('goal') or ''),
                    'action': str(item.get('action') or 'update-skill'),
                    'risk_budget': str(item.get('risk_budget') or 'low'),
                    'confidence': str(item.get('confidence') or 'medium'),
                    'files': _decision_spec_rows(item.get('files')),
                    'acceptance': _decision_spec_rows(item.get('acceptance')),
                    **normalize_task_kernel_metadata_snapshot(item),
                }
            )
            source_counts['skills'] += 1
    specs.sort(key=lambda row: (-int(row.get('score') or 0), str(row.get('id') or '')))
    return specs[:max_decisions], source_counts


def _decision_spec_rows(value: object) -> List[str]:
    """Normalize list-like decision-spec payloads into stable string rows."""
    if not isinstance(value, list):
        return []
    rows: List[str] = []
    seen = set()
    for item in value:
        token = str(item or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        rows.append(token)
    return rows


def _run_commands(
    *, root: Path, commands: Sequence[Sequence[str]], dry_run: bool
) -> List[Dict[str, object]]:
    """Run command sequence and collect compact execution rows."""
    rows: List[Dict[str, object]] = []
    for command in commands:
        command_list = list(command)
        if dry_run:
            rows.append(
                {
                    'command': command_list,
                    'exit_code': 0,
                    'stdout': '',
                    'stderr': '',
                    'dry_run': True,
                }
            )
            continue
        result = run_command(command_list, cwd=root, check=False, capture_output=True)
        rows.append(
            {
                'command': command_list,
                'exit_code': int(result.returncode),
                'stdout': _truncate_text(result.stdout or ''),
                'stderr': _truncate_text(result.stderr or ''),
                'dry_run': False,
            }
        )
    return rows


def _first_failure(rows: Sequence[Dict[str, object]]) -> int:
    """Return first non-zero exit code or zero."""
    for row in rows:
        code = int(row.get('exit_code', 0))
        if code != 0:
            return code
    return 0


def _git_status_paths(root: Path) -> List[str]:
    """Return normalized changed paths from git status --porcelain."""
    result = run_command(
        ['git', 'status', '--porcelain'], cwd=root, check=False, capture_output=True
    )
    if result.returncode != 0:
        return []
    paths: List[str] = []
    for line in (result.stdout or '').splitlines():
        raw = line[3:].strip() if len(line) >= 3 else line.strip()
        if not raw:
            continue
        if ' -> ' in raw:
            _, _, rhs = raw.partition(' -> ')
            raw = rhs.strip()
        paths.append(raw.replace('\\', '/'))
    return sorted(set(paths))


def _git_diff_numstat(root: Path) -> Dict[str, Dict[str, int]]:
    """Return git diff --numstat map keyed by normalized path."""
    result = run_command(['git', 'diff', '--numstat'], cwd=root, check=False, capture_output=True)
    if result.returncode != 0:
        return {}
    rows: Dict[str, Dict[str, int]] = {}
    for line in (result.stdout or '').splitlines():
        parts = line.strip().split('\t')
        if len(parts) != 3:
            continue
        added_raw, removed_raw, path_raw = parts
        path = str(path_raw).replace('\\', '/').strip()
        if not path:
            continue
        added = _safe_int(added_raw)
        removed = _safe_int(removed_raw)
        rows[path] = {'added': added, 'removed': removed}
    return rows


def _diff_numstat_delta(
    *,
    baseline: Dict[str, Dict[str, int]],
    after: Dict[str, Dict[str, int]],
) -> Dict[str, int]:
    """Return incremental added/removed line counts from baseline to after."""
    added_total = 0
    removed_total = 0
    keys = set(baseline).union(set(after))
    for key in keys:
        base = baseline.get(key, {})
        now = after.get(key, {})
        base_added = int(base.get('added', 0))
        base_removed = int(base.get('removed', 0))
        now_added = int(now.get('added', 0))
        now_removed = int(now.get('removed', 0))
        added_total += max(0, now_added - base_added)
        removed_total += max(0, now_removed - base_removed)
    return {'added_lines': added_total, 'removed_lines': removed_total}


def _decision_spec_coverage(
    *,
    decision_specs_path: Path,
    changed_files: Sequence[str],
) -> Dict[str, object]:
    """Evaluate whether changed files are covered by decision specs."""
    if not changed_files:
        return {'ok': True, 'reason': 'no_new_changed_files', 'uncovered': []}
    payload = load_artifact_mapping(decision_specs_path)
    items = payload.get('items')
    if not isinstance(items, list):
        return {
            'ok': False,
            'reason': 'missing_decision_specs',
            'uncovered': sorted(set(changed_files)),
        }
    covered: set = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        files = item.get('files')
        if not isinstance(files, list):
            continue
        for file_item in files:
            token = str(file_item or '').replace('\\', '/').strip()
            if token:
                covered.add(token)
    uncovered = sorted(
        {str(path).replace('\\', '/') for path in changed_files if path not in covered}
    )
    return {
        'ok': len(uncovered) == 0,
        'reason': 'ok' if len(uncovered) == 0 else 'uncovered_changed_files',
        'covered': sorted(covered)[:200],
        'uncovered': uncovered,
    }


def _apply_rollback_patch(
    *, root: Path, rollback_patch: Path, timeout_seconds: int
) -> Dict[str, object]:
    """Apply reverse rollback patch and return command result."""
    result = run_command(
        ['git', 'apply', '-R', str(rollback_patch)],
        cwd=root,
        check=False,
        capture_output=True,
        timeout=float(timeout_seconds),
    )
    return {
        'attempted': True,
        'ok': int(result.returncode) == 0,
        'exit_code': int(result.returncode),
        'stdout': _truncate_text(result.stdout or ''),
        'stderr': _truncate_text(result.stderr or ''),
    }


def _safe_int(value: str) -> int:
    """Parse integer best-effort for numstat parsing."""
    try:
        return int(str(value).strip())
    except ValueError:
        return 0


def _record_memory_summary(
    *,
    memory_db_path: Path,
    memory_log_path: Path,
    report: Dict[str, object],
) -> None:
    """Persist compact cycle memory into SQLite + JSONL."""
    memory_db_path.parent.mkdir(parents=True, exist_ok=True)
    memory_log_path.parent.mkdir(parents=True, exist_ok=True)
    payload_text = json.dumps(report, ensure_ascii=True)
    with sqlite3.connect(str(memory_db_path)) as conn:
        conn.execute(
            'CREATE TABLE IF NOT EXISTS autonomy_memory ('
            'id INTEGER PRIMARY KEY AUTOINCREMENT, '
            'ts TEXT NOT NULL, '
            'cycle_id TEXT NOT NULL, '
            'status TEXT NOT NULL, '
            'payload_json TEXT NOT NULL'
            ')'
        )
        conn.execute(
            'INSERT INTO autonomy_memory (ts, cycle_id, status, payload_json) VALUES (?, ?, ?, ?)',
            (
                _utc_now(),
                str(report.get('cycle_id') or ''),
                str(report.get('summary', {}).get('status') or 'unknown'),
                payload_text,
            ),
        )
        conn.commit()
    append_jsonl_mapping(memory_log_path, report, ensure_parent=True)


def _truncate_text(value: str) -> str:
    """Truncate command output for compact report storage."""
    if len(value) <= MAX_OUTPUT_CHARS:
        return value
    return value[:MAX_OUTPUT_CHARS] + '\n...[truncated]...'


def _utc_now() -> str:
    """Return ISO UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _utc_compact() -> str:
    """Return compact UTC timestamp for IDs."""
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
