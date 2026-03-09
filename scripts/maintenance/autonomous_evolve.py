"""Run an unattended auto-repair and evolution cycle."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import subprocess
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
from typing import Sequence
from typing import Tuple

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from scripts.maintenance import autonomous_evolve_causality as causality_helpers
from scripts.maintenance import autonomous_evolve_runtime as runtime_helpers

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

SKILL_TUNE_PROFILE_DEFAULTS: Dict[str, str] = {
    'daily': 'unattended',
    'weekly': 'supervised',
    'full': 'interactive',
}

SKILL_TUNE_PROFILES = {'interactive', 'supervised', 'unattended'}
MAX_CHANGED_FILES_PROFILE_DEFAULTS: Dict[str, Optional[int]] = {
    'daily': 30,
    'weekly': None,
    'full': None,
}

SYNC_DOC_STEP_NAMES = {
    'normalize_markdown_reference_breaks',
    'style_opportunity_autopilot',
    'auto_optimize_docs',
    'fix_doc_format',
    'update_design_doc_counts',
}
SKILL_WEIGHTS_ARTIFACT = causality_helpers.SKILL_WEIGHTS_ARTIFACT
SKILL_OPPORTUNITIES_ARTIFACT = causality_helpers.SKILL_OPPORTUNITIES_ARTIFACT
SKILL_CAUSALITY_REPORT_NAME = causality_helpers.SKILL_CAUSALITY_REPORT_NAME
CAUSALITY_HISTORY_GLOB = causality_helpers.CAUSALITY_HISTORY_GLOB
CAUSALITY_ALERT_HISTORY_LIMIT = causality_helpers.CAUSALITY_ALERT_HISTORY_LIMIT
CAUSALITY_ALERT_MIN_STREAK = causality_helpers.CAUSALITY_ALERT_MIN_STREAK
MANUAL_WINDOW_LOCK_RELATIVE = Path('var/tools/autonomous/locks/manual-window.lock')

_DEFAULTS = SimpleNamespace(
    profile='daily',
    policy_mode=None,
    test_mode=None,
    skill_tune_profile=None,
    max_changed_files=None,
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
    commit_retries=2,
    commit_no_verify_fallback=True,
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
    skill_tune_profile: Optional[str] = typer.Option(
        _DEFAULTS.skill_tune_profile,
        '--skill-tune-profile',
        help='Skill opportunity tuning profile override: interactive, supervised, unattended.',
    ),
    max_changed_files: Optional[int] = typer.Option(
        _DEFAULTS.max_changed_files,
        '--max-changed-files',
        min=0,
        help='Fail when this run introduces more changed files than budget.',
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
    commit_retries: int = typer.Option(
        _DEFAULTS.commit_retries,
        '--commit-retries',
        min=0,
        help='Retry count for auto-commit after running repair hooks.',
    ),
    commit_no_verify_fallback: bool = typer.Option(
        _DEFAULTS.commit_no_verify_fallback,
        '--commit-no-verify-fallback/--no-commit-no-verify-fallback',
        help='Allow --no-verify fallback when auto-commit retries are exhausted.',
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
        skill_tune_profile=skill_tune_profile,
        max_changed_files=max_changed_files,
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
        commit_retries=commit_retries,
        commit_no_verify_fallback=commit_no_verify_fallback,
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
    skill_tune_profile = _resolve_skill_tune_profile(args)
    max_changed_files = _resolve_max_changed_files(args)
    return _run_cycle(
        args,
        policy_mode=policy_mode,
        test_mode=test_mode,
        skill_tune_profile=skill_tune_profile,
        max_changed_files=max_changed_files,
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


_safe_id = runtime_helpers._safe_id
_git_status = runtime_helpers._git_status
_should_step = runtime_helpers._should_step


def _profile_defaults(profile: str) -> Dict[str, object]:
    """Return profile defaults."""
    if profile not in PROFILE_DEFAULTS:
        raise typer.BadParameter('profile must be daily, weekly, or full.')
    return PROFILE_DEFAULTS[profile]


_build_policy_command = runtime_helpers._build_policy_command
_build_test_command = runtime_helpers._build_test_command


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


def _resolve_skill_tune_profile(args: SimpleNamespace) -> str:
    """Resolve skill-tuning profile for opportunity weight learning."""
    profile = str(args.skill_tune_profile or SKILL_TUNE_PROFILE_DEFAULTS[args.profile]).strip()
    if profile not in SKILL_TUNE_PROFILES:
        raise typer.BadParameter(
            'skill-tune-profile must be interactive, supervised, or unattended.'
        )
    return profile


def _resolve_max_changed_files(args: SimpleNamespace) -> Optional[int]:
    """Resolve change budget from explicit option or profile defaults."""
    if args.max_changed_files is not None:
        return int(args.max_changed_files)
    return MAX_CHANGED_FILES_PROFILE_DEFAULTS.get(args.profile)


def _resolve_sync_mcp_profile(root: Path) -> str:
    """Resolve highest-coverage validate gate profile from MCP assembly contract set."""
    try:
        assembly = load_mcp_assembly(root=root)
    except ConfigError as exc:
        raise typer.BadParameter(str(exc)) from exc
    candidate_profiles = list(assembly.contract_profiles) or list(assembly.profiles.keys())
    if not candidate_profiles:
        raise typer.BadParameter('No MCP profiles available in assembly config.')

    ranked: List[Tuple[int, str]] = []
    for profile_name in candidate_profiles:
        required = assembly.resolve_gate_required_servers(profile_name, 'validate')
        ranked.append((len(required), profile_name))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    return ranked[0][1]


def _emit_profile_settings(
    evidence: EvidenceSession,
    *,
    profile: str,
    mcp_profile: str,
    policy_mode: str,
    test_mode: str,
    skill_tune_profile: str,
    max_changed_files: Optional[int],
    docs_enabled: bool,
    maintenance_enabled: bool,
    sync_enabled: bool,
    run_id: str,
) -> None:
    """Emit profile settings."""
    evidence.emit(f'profile={profile}')
    evidence.emit(f'mcp_profile={mcp_profile}')
    evidence.emit(f'policy_mode={policy_mode}')
    evidence.emit(f'test_mode={test_mode}')
    evidence.emit(f'skill_tune_profile={skill_tune_profile}')
    evidence.emit(f'max_changed_files={max_changed_files}')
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


def _run_stage(
    *,
    enabled: bool,
    runner: Callable[[], int],
    continue_on_failure: bool,
    exit_code: int,
) -> Tuple[int, bool]:
    """Run one execution stage."""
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
    exit_code, stop = _run_stage(
        enabled=ctx.sync_enabled,
        runner=lambda: _run_step_list(
            _sync_steps(
                include_docs=ctx.docs_enabled,
                skill_tune_profile=ctx.skill_tune_profile,
                mcp_profile=ctx.mcp_profile,
            ),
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

    exit_code, stop = _run_stage(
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

    exit_code, stop = _run_stage(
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
    exit_code, stop = _run_stage(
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

    exit_code, stop = _run_stage(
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
        code = _commit_changes(
            ctx.root,
            args.commit_message,
            ctx.evidence,
            env=ctx.env,
            retries=args.commit_retries,
            no_verify_fallback=args.commit_no_verify_fallback,
        )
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
    mcp_profile: str
    policy_mode: str
    test_mode: str
    skill_tune_profile: str
    docs_enabled: bool
    maintenance_enabled: bool
    sync_enabled: bool


class _SummaryContext(NamedTuple):
    """Summary context."""

    run_id: str
    profile: str
    mcp_profile: str
    policy_mode: str
    test_mode: str
    skill_tune_profile: str
    max_changed_files: Optional[int]
    docs_enabled: bool
    maintenance_enabled: bool
    sync_enabled: bool
    introduced_changed_files: int
    introduced_changed_paths: List[str]
    change_budget_exceeded: bool
    started_at: str
    finished_at: str
    steps: List[Dict[str, object]]
    git_before: List[str]
    git_after: List[str]
    skill_causality_report: Dict[str, object]
    skill_causality_report_path: Optional[str]


class _ChangeBudgetResult(NamedTuple):
    """Change budget evaluation result."""

    max_changed_files: Optional[int]
    introduced_changed_files: int
    introduced_changed_paths: List[str]
    exceeded: bool


def _write_summary(evidence: EvidenceSession, ctx: _SummaryContext) -> Optional[Path]:
    """Write summary."""
    if not evidence.evidence_dir:
        return None
    summary_path = evidence.evidence_dir / 'autonomous-evolve.json'
    payload = {
        'run_id': ctx.run_id,
        'profile': ctx.profile,
        'mcp_profile': ctx.mcp_profile,
        'policy_mode': ctx.policy_mode,
        'test_mode': ctx.test_mode,
        'skill_tune_profile': ctx.skill_tune_profile,
        'max_changed_files': ctx.max_changed_files,
        'docs_enabled': ctx.docs_enabled,
        'maintenance_enabled': ctx.maintenance_enabled,
        'sync_enabled': ctx.sync_enabled,
        'introduced_changed_files': ctx.introduced_changed_files,
        'introduced_changed_paths': ctx.introduced_changed_paths,
        'change_budget_exceeded': ctx.change_budget_exceeded,
        'started_at': ctx.started_at,
        'finished_at': ctx.finished_at,
        'steps': ctx.steps,
        'git_status_before': ctx.git_before,
        'git_status_after': ctx.git_after,
        'skill_causality_report': ctx.skill_causality_report,
        'skill_causality_report_path': ctx.skill_causality_report_path,
    }
    with summary_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n')
    return summary_path


_capture_skill_snapshot = causality_helpers._capture_skill_snapshot
_load_json_object = causality_helpers._load_json_object
_extract_scoring = causality_helpers._extract_scoring
_extract_opportunity_rows = causality_helpers._extract_opportunity_rows
_build_skill_causality_report = causality_helpers._build_skill_causality_report
_weight_deltas = causality_helpers._weight_deltas
_ranking_deltas = causality_helpers._ranking_deltas
_infer_weight_rank_links = causality_helpers._infer_weight_rank_links
_build_causality_divergence_alerts = causality_helpers._build_causality_divergence_alerts
_build_auto_denoise_recommendations = causality_helpers._build_auto_denoise_recommendations
_load_recent_causality_reports = causality_helpers._load_recent_causality_reports
_collect_diverged_domains = causality_helpers._collect_diverged_domains
_collect_shift_domains = causality_helpers._collect_shift_domains
_leading_membership_streak = causality_helpers._leading_membership_streak
_domain_mean_score = causality_helpers._domain_mean_score
_step_status = causality_helpers._step_status
_write_skill_causality_report = causality_helpers._write_skill_causality_report
_safe_int = causality_helpers._safe_int
_safe_float = causality_helpers._safe_float
_parse_ts = causality_helpers._parse_ts
_load_json = causality_helpers._load_json


def _sync_steps(
    *,
    include_docs: bool,
    skill_tune_profile: str,
    mcp_profile: str,
) -> List[Dict[str, object]]:
    """Return sync steps."""
    apply_mode, canary_create_limit = _sync_apply_mode(skill_tune_profile)
    sync_skill_command: List[str] = [
        sys.executable,
        'scripts/maintenance/sync_skill_evolution_tasks.py',
        '--apply',
        '--policy-json',
        'var/artifacts/skills/opportunity_sync_policy.json',
        '--apply-mode',
        apply_mode,
    ]
    if apply_mode == 'canary':
        sync_skill_command.extend(['--canary-create-limit', str(canary_create_limit)])
    steps = [
        {
            'name': 'mcp_gate_validate',
            'command': [
                sys.executable,
                '-m',
                'di_effect_tooling.mcp',
                'gate',
                '--profile',
                mcp_profile,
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
            'command': [
                sys.executable,
                'scripts/maintenance/tune_skill_opportunity_weights.py',
                '--profile',
                skill_tune_profile,
            ],
        },
        {
            'name': 'discover_skill_opportunities',
            'command': [sys.executable, 'scripts/maintenance/discover_skill_opportunities.py'],
        },
        {
            'name': 'tune_skill_sync_policy',
            'command': [
                sys.executable,
                'scripts/maintenance/tune_skill_sync_policy.py',
                '--profile',
                skill_tune_profile,
            ],
        },
        {
            'name': 'discover_refactor_opportunities',
            'command': [sys.executable, 'scripts/maintenance/discover_refactor_opportunities.py'],
        },
        {
            'name': 'sync_skill_evolution_tasks',
            'command': sync_skill_command,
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


def _sync_apply_mode(skill_tune_profile: str) -> Tuple[str, int]:
    """Map tune profile to unattended apply mode for skill task sync."""
    if skill_tune_profile == 'interactive':
        return 'full', 0
    if skill_tune_profile == 'supervised':
        return 'canary', 2
    return 'canary', 1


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


def _status_paths(lines: List[str]) -> List[str]:
    """Extract normalized paths from git status --porcelain lines."""
    paths: List[str] = []
    for line in lines:
        raw = line.rstrip()
        raw = raw[3:].strip() if len(raw) >= 4 and raw[2] == ' ' else raw.strip()
        if not raw:
            continue
        if ' -> ' in raw:
            raw = raw.split(' -> ', 1)[1].strip()
        if raw:
            paths.append(raw)
    return paths


def _evaluate_change_budget(
    *,
    git_before: List[str],
    git_after: List[str],
    max_changed_files: Optional[int],
) -> _ChangeBudgetResult:
    """Evaluate how many changed paths were introduced by this run."""
    before_paths = set(_status_paths(git_before))
    after_paths = set(_status_paths(git_after))
    introduced = sorted(after_paths - before_paths)
    introduced_count = len(introduced)
    exceeded = max_changed_files is not None and introduced_count > max_changed_files
    return _ChangeBudgetResult(
        max_changed_files=max_changed_files,
        introduced_changed_files=introduced_count,
        introduced_changed_paths=introduced,
        exceeded=exceeded,
    )


def _emit_command_output(
    evidence: EvidenceSession,
    *,
    stdout: Optional[str],
    stderr: Optional[str],
) -> None:
    """Emit captured stdout/stderr lines."""
    for stream in (stdout or '', stderr or ''):
        for line in stream.splitlines():
            if line.strip():
                evidence.emit(line)


def _run_logged_command(
    command: Sequence[str],
    *,
    root: Path,
    evidence: EvidenceSession,
    env: Dict[str, str],
) -> subprocess.CompletedProcess:
    """Run command with captured output and forward lines into evidence logs."""
    evidence.emit('> {0}'.format(' '.join(command)))
    result = run_command(command, cwd=root, env=env, capture_output=True)
    _emit_command_output(
        evidence,
        stdout=result.stdout if isinstance(result.stdout, str) else '',
        stderr=result.stderr if isinstance(result.stderr, str) else '',
    )
    return result


def _run_commit_fixers(root: Path, evidence: EvidenceSession, *, env: Dict[str, str]) -> None:
    """Run lightweight auto-fixers before re-attempting commit."""
    fixer_steps = [
        (
            'pre-commit (all files)',
            [sys.executable, '-m', 'pre_commit', 'run', '--all-files', '--hook-stage', 'manual'],
            (0, 1),  # pre-commit returns 1 when hooks auto-fix files.
        ),
        (
            'cross-platform autofix',
            [
                sys.executable,
                '-m',
                'scripts.checks.check_cross_platform_compat',
                '--fix',
                '--report-path',
                'var/reports/compliance/cross-platform-compat.json',
            ],
            (0,),
        ),
    ]
    for label, command, success_codes in fixer_steps:
        evidence.emit(f'Running commit auto-fixer: {label}')
        result = _run_logged_command(command, root=root, evidence=evidence, env=env)
        if result.returncode in success_codes:
            evidence.emit(f'Auto-fixer finished: {label}')
            continue
        evidence.emit(f'Auto-fixer reported issues: {label} (exit {result.returncode})')


def _is_no_changes_commit_failure(result: subprocess.CompletedProcess) -> bool:
    """Return whether commit failure message indicates no staged changes remain."""
    text = '{0}\n{1}'.format(result.stdout or '', result.stderr or '').lower()
    return 'nothing to commit' in text or 'no changes added to commit' in text


def _manual_window_lock_active(root: Path) -> bool:
    """Return True when manual human execution window lock is active."""
    return (root / MANUAL_WINDOW_LOCK_RELATIVE).exists()


def _commit_changes(  # noqa: PLR0913
    root: Path,
    message: str,
    evidence: EvidenceSession,
    *,
    env: Optional[Dict[str, str]] = None,
    retries: int = 2,
    no_verify_fallback: bool = True,
) -> int:
    """Create a commit with bounded repair retries and optional --no-verify fallback."""
    if _manual_window_lock_active(root):
        evidence.emit(
            'Manual window lock active '
            f'({MANUAL_WINDOW_LOCK_RELATIVE.as_posix()}); skipping autonomous commit.'
        )
        return 0
    status = _git_status()
    if not status:
        evidence.emit('No changes detected; skipping commit.')
        return 0
    run_env = dict(os.environ)
    if env is not None:
        run_env.update(env)
    max_attempts = max(1, int(retries) + 1)
    last_code = 0
    for attempt in range(1, max_attempts + 1):
        evidence.emit(
            f'Creating commit for autonomous changes (attempt {attempt}/{max_attempts})...'
        )
        add_result = _run_logged_command(
            ['git', 'add', '-A'],
            root=root,
            evidence=evidence,
            env=run_env,
        )
        if add_result.returncode != 0:
            return add_result.returncode
        commit_result = _run_logged_command(
            ['git', 'commit', '-m', message],
            root=root,
            evidence=evidence,
            env=run_env,
        )
        if commit_result.returncode == 0:
            return 0
        if _is_no_changes_commit_failure(commit_result):
            evidence.emit('No staged changes remain after hook auto-fixes; skipping commit.')
            return 0
        last_code = commit_result.returncode
        if attempt < max_attempts:
            evidence.emit('Commit failed; running auto-fixers before retry.')
            _run_commit_fixers(root, evidence, env=run_env)

    if no_verify_fallback:
        if _manual_window_lock_active(root):
            evidence.emit(
                'Manual window lock became active before fallback commit; skipping autonomous commit.'
            )
            return 0
        evidence.emit('Commit retries exhausted; attempting --no-verify fallback.')
        add_result = _run_logged_command(
            ['git', 'add', '-A'],
            root=root,
            evidence=evidence,
            env=run_env,
        )
        if add_result.returncode != 0:
            return add_result.returncode
        commit_result = _run_logged_command(
            ['git', 'commit', '--no-verify', '-m', message],
            root=root,
            evidence=evidence,
            env=run_env,
        )
        if commit_result.returncode == 0 or _is_no_changes_commit_failure(commit_result):
            return 0
        return commit_result.returncode
    evidence.emit('Commit retries exhausted and --no-verify fallback disabled.')
    return last_code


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
    skill_tune_profile: str,
    max_changed_files: Optional[int],
    docs_enabled: bool,
    maintenance_enabled: bool,
    sync_enabled: bool,
) -> int:
    """Run cycle."""
    root = repo_root()
    sync_mcp_profile = _resolve_sync_mcp_profile(root)
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='autonomous-evolve.log',
        metadata={
            'tool': 'autonomous_evolve',
            'profile': args.profile,
            'policy_mode': policy_mode,
            'test_mode': test_mode,
            'skill_tune_profile': skill_tune_profile,
            'max_changed_files': max_changed_files,
            'docs': docs_enabled,
            'maintenance': maintenance_enabled,
            'sync': sync_enabled,
            'mcp_profile': sync_mcp_profile,
            'commit': args.commit,
            'commit_retries': args.commit_retries,
            'commit_no_verify_fallback': args.commit_no_verify_fallback,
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
            skill_tune_profile=skill_tune_profile,
            max_changed_files=max_changed_files,
            docs_enabled=docs_enabled,
            maintenance_enabled=maintenance_enabled,
            sync_enabled=sync_enabled,
            mcp_profile=sync_mcp_profile,
            run_id=run_id,
        )

    env = apply_pythonpath()
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')

    steps: List[Dict[str, object]] = []
    started_at = _utc_now()
    exit_code = 0
    git_before = _git_status()
    before_skill_snapshot = _capture_skill_snapshot(root)
    change_budget = _ChangeBudgetResult(
        max_changed_files=max_changed_files,
        introduced_changed_files=0,
        introduced_changed_paths=[],
        exceeded=False,
    )

    try:
        exec_ctx = _ExecutionContext(
            env=env,
            root=root,
            evidence=evidence,
            steps=steps,
            mcp_profile=sync_mcp_profile,
            policy_mode=policy_mode,
            test_mode=test_mode,
            skill_tune_profile=skill_tune_profile,
            docs_enabled=docs_enabled,
            maintenance_enabled=maintenance_enabled,
            sync_enabled=sync_enabled,
        )
        exit_code = _execute_steps(args, exec_ctx)
    finally:
        finished_at = _utc_now()
        git_after = _git_status()
        after_skill_snapshot = _capture_skill_snapshot(root)
        skill_causality_report = _build_skill_causality_report(
            before_snapshot=before_skill_snapshot,
            after_snapshot=after_skill_snapshot,
            steps=steps,
            root=root,
        )
        skill_causality_report_path = _write_skill_causality_report(
            evidence,
            skill_causality_report,
        )
        change_budget = _evaluate_change_budget(
            git_before=git_before,
            git_after=git_after,
            max_changed_files=max_changed_files,
        )
        if change_budget.exceeded:
            evidence.emit(
                'Change budget exceeded: introduced_changed_files={0} > max_changed_files={1}'.format(
                    change_budget.introduced_changed_files,
                    change_budget.max_changed_files,
                )
            )
            if exit_code == 0:
                exit_code = 2
        summary_ctx = _SummaryContext(
            run_id=run_id,
            profile=args.profile,
            mcp_profile=sync_mcp_profile,
            policy_mode=policy_mode,
            test_mode=test_mode,
            skill_tune_profile=skill_tune_profile,
            max_changed_files=max_changed_files,
            docs_enabled=docs_enabled,
            maintenance_enabled=maintenance_enabled,
            sync_enabled=sync_enabled,
            introduced_changed_files=change_budget.introduced_changed_files,
            introduced_changed_paths=change_budget.introduced_changed_paths,
            change_budget_exceeded=change_budget.exceeded,
            started_at=started_at,
            finished_at=finished_at,
            steps=steps,
            git_before=git_before,
            git_after=git_after,
            skill_causality_report=skill_causality_report,
            skill_causality_report_path=(
                str(skill_causality_report_path) if skill_causality_report_path else None
            ),
        )
        summary_path = _write_summary(evidence, summary_ctx)
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'autonomous_evolve',
            extra={
                'status': status,
                'exit_code': exit_code,
                'profile': args.profile,
                'mcp_profile': sync_mcp_profile,
                'max_changed_files': max_changed_files,
                'introduced_changed_files': change_budget.introduced_changed_files,
                'change_budget_exceeded': change_budget.exceeded,
                'summary': str(summary_path) if summary_path else None,
                'skill_causality_report': (
                    str(skill_causality_report_path) if skill_causality_report_path else None
                ),
            },
        )
        evidence.close(status=status, exit_code=exit_code)
    return exit_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
