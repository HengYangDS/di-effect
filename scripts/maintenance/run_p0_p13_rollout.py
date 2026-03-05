"""Execute the P0-P13 autonomy rollout lanes and emit a consolidated report."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Sequence

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    fast=False,
    fail_fast=True,
    report_path='var/artifacts/autonomy/p0_p13_rollout_report.json',
)
_AUTONOMY_PROJECT_NAME = 'di-effect-autonomy'
_AUTONOMY_COMPOSE_FILE = 'tools/autonomy/docker-compose.autonomy-dev.yml'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run P0-P13 rollout phases.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    fast: bool = typer.Option(
        _DEFAULTS.fast,
        '--fast',
        help='Use lighter commands for heavy phases.',
    ),
    fail_fast: bool = typer.Option(
        _DEFAULTS.fail_fast,
        '--fail-fast/--keep-going',
        help='Stop after first failed command.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Output JSON report path.',
    ),
    config_path: str = CONFIG_OPTION,
    config_section: str = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run P0-P13 rollout command sequence."""
    args = SimpleNamespace(
        fast=fast,
        fail_fast=fail_fast,
        report_path=report_path,
    )
    apply_cli_options(
        ctx,
        args,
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
    """Execute rollout phases and write report."""
    root = repo_root()
    commands = _phase_commands(fast=bool(args.fast))
    records: List[Dict[str, object]] = []
    for row in commands:
        phase = str(row['phase'])
        label = str(row['label'])
        command = list(row['command'])
        emit_line('Running {0}: {1}'.format(phase, label))
        result = run_command(command, cwd=root, capture_output=True, check=False)
        exit_code = int(result.returncode)
        records.append(
            {
                'phase': phase,
                'label': label,
                'command': command,
                'exit_code': exit_code,
                'stdout': str(result.stdout or ''),
                'stderr': str(result.stderr or ''),
            }
        )
        if exit_code != 0 and bool(args.fail_fast):
            break

    failed = [item for item in records if int(item.get('exit_code', 1)) != 0]
    payload = {
        'generated_at': _utc_now(),
        'ok': len(failed) == 0,
        'fast': bool(args.fast),
        'fail_fast': bool(args.fail_fast),
        'records': records,
        'failed': failed,
    }
    report_path = _resolve_path(root, str(args.report_path))
    _write_json(report_path, payload)
    emit_line(
        'P0-P13 rollout finished: total={0} failed={1} report={2}'.format(
            len(records), len(failed), report_path
        )
    )
    return 0 if not failed else 1


def _phase_commands(*, fast: bool) -> List[Dict[str, object]]:
    """Return rollout command sequence."""
    python = sys.executable
    p4_matrix_command = (
        [
            'docker',
            'exec',
            'di-effect-autonomy-runtime',
            'autonomy-ci-emulators',
            'check',
        ]
        if fast
        else [
            'docker',
            'exec',
            'di-effect-autonomy-runtime',
            'autonomy-ci-emulators',
            'both',
            '--act-workflow',
            '.config/ci/act.local.matrix.yml',
            '--gitlab-pipeline-file',
            '.config/ci/gitlab-ci.local.matrix.yml',
        ]
    )
    p4_tox_command = [
        'docker',
        'exec',
        'di-effect-autonomy-runtime',
        'python',
        '-m',
        'tox',
        '-av',
    ]
    p10_ci_pipeline = (
        [
            python,
            '-m',
            'scripts.run.run_ci_pipeline',
            '--mode',
            'fast',
            '--auto-discover-refactor-opportunities',
            '--auto-discover-skill-opportunities',
        ]
        if fast
        else [
            python,
            '-m',
            'scripts.run.run_ci_pipeline',
            '--mode',
            'full',
            '--check-hosted-templates',
            '--hosted-templates-require-present',
            '--auto-discover-refactor-opportunities',
            '--auto-sync-refactor-tasks',
            '--auto-discover-skill-opportunities',
            '--auto-sync-skill-tasks',
        ]
    )
    p13_diff_validation = [
        python,
        '-m',
        'scripts.maintenance.run_diff_validation',
        '--run-policy',
        '--run-tests',
        '--changed-only',
        '--tests-fast' if fast else '--tests-full',
    ]
    p11_ingest = [
        python,
        '-m',
        'scripts.maintenance.ingest_external_knowledge',
        '--max-sources',
        '5' if fast else '20',
    ]
    base = _base_commands(p4_matrix_command=p4_matrix_command, p4_tox_command=p4_tox_command)
    return [
        *base,
        {
            'phase': 'P7',
            'label': 'single-agent scout lane',
            'command': _single_agent_phase_command(python=python, phase='scout', fast=fast),
        },
        {
            'phase': 'P7',
            'label': 'single-agent architect lane',
            'command': _single_agent_phase_command(python=python, phase='architect', fast=fast),
        },
        {
            'phase': 'P8',
            'label': 'runtime doctor strict',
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
            'phase': 'P8',
            'label': 'process lifecycle audit strict',
            'command': [python, '-m', 'scripts.maintenance.audit_process_lifecycle', '--strict'],
        },
        {
            'phase': 'P9',
            'label': 'format selection policy check',
            'command': [python, '-m', 'scripts.checks.check_format_selection'],
        },
        {
            'phase': 'P9',
            'label': 'governance mapping sync',
            'command': [python, '-m', 'scripts.generate.generate_governance_mapping'],
        },
        {
            'phase': 'P9',
            'label': 'governance scorecard update',
            'command': [python, '-m', 'scripts.maintenance.generate_governance_scorecard'],
        },
        {
            'phase': 'P9',
            'label': 'shim and deprecated surface check',
            'command': [python, '-m', 'scripts.checks.check_no_shims_or_deprecated'],
        },
        {
            'phase': 'P10',
            'label': 'py36 compatibility fast gate',
            'command': [python, '-m', 'scripts.checks.check_py36_compat', '--changed-only'],
        },
        {
            'phase': 'P10',
            'label': 'ci pipeline parity lane',
            'command': p10_ci_pipeline,
        },
        {
            'phase': 'P11',
            'label': 'ingest external knowledge',
            'command': p11_ingest,
        },
        {
            'phase': 'P11',
            'label': 'maintain autonomy memory',
            'command': [python, '-m', 'scripts.maintenance.maintain_autonomy_memory'],
        },
        {
            'phase': 'P11',
            'label': 'tune skill sync policy',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_skill_sync_policy',
                '--profile',
                'unattended',
            ],
        },
        {
            'phase': 'P12',
            'label': 'sync refactor tasks',
            'command': [
                python,
                '-m',
                'scripts.maintenance.sync_refactor_opportunity_tasks',
                '--apply',
            ],
        },
        {
            'phase': 'P12',
            'label': 'sync skill evolution tasks',
            'command': [python, '-m', 'scripts.maintenance.sync_skill_evolution_tasks', '--apply'],
        },
        {
            'phase': 'P13',
            'label': 'convergence diff validation',
            'command': p13_diff_validation,
        },
        {
            'phase': 'P13',
            'label': 'collaboration hardening gate',
            'command': [
                python,
                '-m',
                'scripts.maintenance.harden_collaboration',
                '--refresh-cli-metadata',
                '--fail-on-open',
            ],
        },
        {
            'phase': 'P13',
            'label': 'final policy gate',
            'command': [python, '-m', 'scripts.run.run_policy'],
        },
    ]


def _base_commands(
    *, p4_matrix_command: Sequence[str], p4_tox_command: Sequence[str]
) -> List[Dict[str, object]]:
    """Return shared P0-P6 command set."""
    python = sys.executable
    return [
        {
            'phase': 'P0',
            'label': 'docker runtime doctor',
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
                '--no-exclusive',
            ],
        },
        {
            'phase': 'P1',
            'label': 'discover refactor opportunities',
            'command': [python, '-m', 'scripts.maintenance.discover_refactor_opportunities'],
        },
        {
            'phase': 'P1',
            'label': 'discover skill opportunities',
            'command': [python, '-m', 'scripts.maintenance.discover_skill_opportunities'],
        },
        {
            'phase': 'P2',
            'label': 'sync refactor tasks',
            'command': [
                python,
                '-m',
                'scripts.maintenance.sync_refactor_opportunity_tasks',
                '--apply',
            ],
        },
        {
            'phase': 'P3',
            'label': 'build repo graph index',
            'command': [python, '-m', 'scripts.maintenance.build_repo_graph_index'],
        },
        {
            'phase': 'P3',
            'label': 'generate abstraction recommendations',
            'command': [python, '-m', 'scripts.maintenance.generate_abstraction_recommendations'],
        },
        {
            'phase': 'P4',
            'label': 'run CI emulators matrix',
            'command': list(p4_matrix_command),
        },
        {
            'phase': 'P4',
            'label': 'run tox docker matrix',
            'command': list(p4_tox_command),
        },
        {
            'phase': 'P5',
            'label': 'tune skill opportunity weights',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_skill_opportunity_weights',
                '--profile',
                'unattended',
            ],
        },
        {
            'phase': 'P5',
            'label': 'sync skill evolution tasks',
            'command': [python, '-m', 'scripts.maintenance.sync_skill_evolution_tasks', '--apply'],
        },
        {
            'phase': 'P6',
            'label': 'collaboration health gate',
            'command': [
                python,
                '-m',
                'scripts.maintenance.harden_collaboration',
                '--refresh-cli-metadata',
                '--fail-on-open',
            ],
        },
        {
            'phase': 'P6',
            'label': 'section header scaffolding (changed)',
            'command': [
                python,
                '-m',
                'scripts.maintenance.scaffold_section_headers',
                '--changed-only',
            ],
        },
        {
            'phase': 'P6',
            'label': 'governance weekly report',
            'command': [
                python,
                '-m',
                'scripts.maintenance.generate_governance_weekly_report',
            ],
        },
        {
            'phase': 'P6',
            'label': 'governance scorecard report',
            'command': [
                python,
                '-m',
                'scripts.maintenance.generate_governance_scorecard',
            ],
        },
        {
            'phase': 'P6',
            'label': 'policy gate',
            'command': [python, '-m', 'scripts.run.run_policy'],
        },
    ]


def _single_agent_phase_command(*, python: str, phase: str, fast: bool) -> List[str]:
    """Build single-agent role command."""
    return [
        python,
        '-m',
        'scripts.maintenance.run_single_agent_orchestrator',
        '--profile',
        'daily' if fast else 'weekly',
        '--phase',
        phase,
        '--verify-mode',
        'fast' if fast else 'full',
    ]


def _resolve_path(root: Path, value: str) -> Path:
    """Resolve absolute or repo-relative path."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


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
