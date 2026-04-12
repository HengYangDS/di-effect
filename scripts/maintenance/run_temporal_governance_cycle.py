"""Run unattended temporal governance cycle and emit consolidated report."""

# ============================================================================
# Imports
# ============================================================================

import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Sequence

from di_effect_orchestration import temporal_autonomy as temporal_domain
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_timed_command
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_GOVERNANCE_CYCLE_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL
from scripts.maintenance import manage_temporal_runtime

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_RUN_TEMPORAL_GOVERNANCE_CYCLE_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/run_temporal_governance_cycle.toml')
_PROFILE_PKGDATA_REL = (
    'pkgdata',
    'profiles',
    'automation',
    'run_temporal_governance_cycle.toml',
)
_TEMPORAL_RUNTIME_REPORT_PATH = str(manage_temporal_runtime._DEFAULTS.report_path)

_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)

_DEFAULTS = SimpleNamespace(
    profile=str(_PROFILE['defaults']['profile']),
    fail_fast=bool(_PROFILE['defaults']['fail_fast']),
    report_path=str(
        _PROFILE['defaults']['report_path'] or AUTONOMY_TEMPORAL_GOVERNANCE_CYCLE_REPORT_JSON
    ),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run unattended temporal governance cycle.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    profile: str = typer.Option(
        _DEFAULTS.profile,
        '--profile',
        help='Cycle profile: unattended, daily, weekly, monthly.',
    ),
    fail_fast: bool = typer.Option(
        _DEFAULTS.fail_fast,
        '--fail-fast/--keep-going',
    ),
    report_path: str = typer.Option(_DEFAULTS.report_path, '--report-path'),
    config_path: str = CONFIG_OPTION,
    config_section: str = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run temporal governance cycle command sequence."""
    args = prepare_cli_args(
        ctx,
        profile=profile,
        fail_fast=fail_fast,
        report_path=report_path,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute governance cycle and write report."""
    root = repo_root()
    profile = _normalize_profile(str(args.profile))
    commands = _stage_commands(profile=profile)
    records: List[Dict[str, object]] = []
    for row in commands:
        stage = str(row['stage'])
        label = str(row['label'])
        command = list(row['command'])
        started_at = _utc_now()
        emit_line('Running {0}: {1}'.format(stage, label))
        result = run_timed_command(command, cwd=root)
        record = temporal_domain.build_execution_record(
            command=command,
            exit_code=int(result.returncode),
            started_at=started_at,
            finished_at=_utc_now(),
            stdout=result.stdout,
            stderr=result.stderr,
            timed_out=bool(result.timed_out),
            elapsed_seconds=float(result.elapsed),
            context={
                'source': 'scripts.maintenance.run_temporal_governance_cycle',
                'stage': stage,
                'label': label,
            },
        )
        records.append(record)
        if int(record.get('exit_code', 0)) != 0 and bool(args.fail_fast):
            break

    failed = [
        item for item in records if str(item.get('status') or '').strip().lower() != 'success'
    ]
    payload = temporal_domain.build_execution_report(
        generated_at=_utc_now(),
        profile=profile,
        fail_fast=bool(args.fail_fast),
        records=records,
        source='scripts.maintenance.run_temporal_governance_cycle',
    )
    report_path = resolve_repo_path(root, str(args.report_path))
    write_json_mapping(report_path, payload, ensure_parent=True)
    emit_line(
        'Temporal governance cycle finished: total={0} failed={1} report={2}'.format(
            len(records),
            len(failed),
            report_path,
        )
    )
    return 0 if not failed else 1


def _stage_commands(*, profile: str) -> List[Dict[str, object]]:
    """Return temporal governance cycle command sequence."""
    python = sys.executable
    commands: List[Dict[str, object]] = [
        {
            'stage': 'governance_bootstrap',
            'label': 'start autonomy runtime',
            'command': [
                python,
                '-m',
                'scripts.maintenance.manage_autonomy_runtime',
                'start',
                '--runtime',
                'auto',
            ],
        },
        {
            'stage': 'governance_bootstrap',
            'label': 'check temporal runtime governance',
            'command': _gate_ci_exec(
                ['python', '-m', 'scripts.checks.check_temporal_runtime_governance']
            ),
        },
        {
            'stage': 'governance_bootstrap',
            'label': 'check execution boundary',
            'command': _gate_ci_exec(['python', '-m', 'scripts.checks.check_execution_boundary']),
        },
        {
            'stage': 'governance_bootstrap',
            'label': 'check spec delta',
            'command': _gate_ci_exec(['python', '-m', 'scripts.checks.check_spec_deltas']),
        },
        {
            'stage': 'runtime_resilience',
            'label': 'recover autonomy runtime',
            'command': [
                python,
                '-m',
                'scripts.maintenance.manage_autonomy_runtime',
                'recover',
                '--runtime',
                'auto',
                '--require-running',
                '--require-healthy',
                '--require-orphan-free',
                '--require-ci-emulation',
                '--no-exclusive',
            ],
        },
        {
            'stage': 'runtime_resilience',
            'label': 'doctor autonomy runtime',
            'command': [
                python,
                '-m',
                'scripts.maintenance.manage_autonomy_runtime',
                'doctor',
                '--runtime',
                'auto',
                '--require-running',
                '--require-healthy',
                '--require-orphan-free',
                '--require-ci-emulation',
                '--strict-audit',
                '--no-exclusive',
            ],
        },
        {
            'stage': 'temporal_capacity',
            'label': 'doctor temporal runtime',
            'command': [
                python,
                '-m',
                'scripts.maintenance.manage_temporal_runtime',
                'doctor',
                '--require-running',
                '--require-healthy',
                '--probe-workflow-status',
                '--max-runtime-fact-rows',
                '500',
                '--report-path',
                _TEMPORAL_RUNTIME_REPORT_PATH,
            ],
        },
        {
            'stage': 'temporal_capacity',
            'label': 'generate temporal capacity report',
            'command': [
                python,
                '-m',
                'scripts.maintenance.generate_temporal_capacity_report',
                '--strict',
            ],
        },
        {
            'stage': 'observability',
            'label': 'capture runtime process inventory',
            'command': [
                python,
                '-m',
                'scripts.maintenance.capture_runtime_process_inventory',
                '--require-running',
            ],
        },
        {
            'stage': 'governance_reporting',
            'label': 'generate governance weekly report',
            'command': [
                python,
                '-m',
                'scripts.maintenance.generate_governance_weekly_report',
            ],
        },
        {
            'stage': 'governance_reporting',
            'label': 'generate governance scorecard',
            'command': [
                python,
                '-m',
                'scripts.maintenance.generate_governance_scorecard',
            ],
        },
    ]
    if profile == 'monthly':
        commands.insert(
            -2,
            {
                'stage': 'observability',
                'label': 'audit process lifecycle strict',
                'command': [
                    python,
                    '-m',
                    'scripts.maintenance.audit_process_lifecycle',
                    '--strict',
                ],
            },
        )
    return commands


def _gate_ci_exec(inner_command: Sequence[str]) -> List[str]:
    """Build docker compose exec command for gate-ci."""
    return [
        'docker',
        'compose',
        '--project-name',
        AUTONOMY_COMPOSE_PROJECT_NAME,
        '-f',
        AUTONOMY_COMPOSE_REL,
        'exec',
        '-T',
        'gate-ci',
        *list(inner_command),
    ]


def _normalize_profile(raw: str) -> str:
    """Normalize profile string."""
    value = str(raw or '').strip().lower()
    if value in {'', 'unattended', 'daily', 'week', 'weekly', 'month', 'monthly'}:
        if value in {'', 'unattended'}:
            return 'unattended'
        if value in {'week', 'weekly'}:
            return 'weekly'
        if value in {'month', 'monthly'}:
            return 'monthly'
        return 'daily'
    raise typer.BadParameter('profile must be one of: unattended, daily, weekly, monthly')


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
