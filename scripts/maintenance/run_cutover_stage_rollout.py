"""Execute P0-P7 unattended rollout lanes and emit a consolidated report."""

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
from typing import Dict
from typing import List
from typing import Optional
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
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.paths.resolution import resolve_optional_repo_path
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    fast=False,
    fail_fast=True,
    capture_checkpoints=True,
    report_path='var/artifacts/autonomy/p0_p7_rollout_report.json',
    checkpoint_output_root='var/state/rollout',
    env_file='.config/env/tools/.env.tools.local',
    no_env_file=False,
)
_PHASE_ORDER = ('P0', 'P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run P0-P7 rollout phases.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    fast: bool = typer.Option(
        _DEFAULTS.fast,
        '--fast',
        help='Use lightweight commands for heavy checks.',
    ),
    fail_fast: bool = typer.Option(
        _DEFAULTS.fail_fast,
        '--fail-fast/--keep-going',
        help='Stop after the first failed command.',
    ),
    capture_checkpoints: bool = typer.Option(
        _DEFAULTS.capture_checkpoints,
        '--capture-checkpoints/--no-capture-checkpoints',
        help='Write rollout checkpoint and handoff artifacts per phase.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Output JSON report path.',
    ),
    checkpoint_output_root: str = typer.Option(
        _DEFAULTS.checkpoint_output_root,
        '--checkpoint-output-root',
        help='Checkpoint output root passed to capture_rollout_checkpoint.',
    ),
    env_file: Optional[str] = typer.Option(
        _DEFAULTS.env_file,
        '--env-file',
        help='Env file to preload before phase commands.',
    ),
    no_env_file: bool = typer.Option(
        _DEFAULTS.no_env_file,
        '--no-env-file',
        help='Disable env-file preload for this rollout.',
    ),
    config_path: str = CONFIG_OPTION,
    config_section: str = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run P0-P7 rollout command sequence."""
    args = SimpleNamespace(
        fast=fast,
        fail_fast=fail_fast,
        capture_checkpoints=capture_checkpoints,
        report_path=report_path,
        checkpoint_output_root=checkpoint_output_root,
        env_file=env_file,
        no_env_file=no_env_file,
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
    command_env = _build_command_env(
        root=root,
        env_file=args.env_file,
        no_env_file=bool(args.no_env_file),
    )

    for row in commands:
        phase = str(row['phase'])
        label = str(row['label'])
        command = list(row['command'])
        expected = [int(item) for item in list(row.get('expected_exit_codes', [0]))]
        emit_line('Running {0}: {1}'.format(phase, label))
        result = run_command(
            command,
            cwd=root,
            env=command_env,
            capture_output=True,
            check=False,
        )
        exit_code = int(result.returncode)
        ok = exit_code in expected
        records.append(
            {
                'phase': phase,
                'label': label,
                'command': command,
                'expected_exit_codes': expected,
                'exit_code': exit_code,
                'ok': ok,
                'stdout': str(result.stdout or ''),
                'stderr': str(result.stderr or ''),
            }
        )
        if not ok and bool(args.fail_fast):
            break

    phases = _phase_status(records)
    report_path = resolve_repo_path(root, str(args.report_path))
    payload = {
        'generated_at': _utc_now(),
        'ok': all(bool(item.get('ok')) for item in phases.values()),
        'fast': bool(args.fast),
        'fail_fast': bool(args.fail_fast),
        'phases': phases,
        'records': records,
    }
    _write_json(report_path, payload)

    checkpoint_failures: List[str] = []
    if bool(args.capture_checkpoints):
        checkpoint_failures = _capture_phase_checkpoints(
            root=root,
            phases=phases,
            report_path=report_path,
            output_root=str(args.checkpoint_output_root),
        )
        if checkpoint_failures:
            payload['checkpoint_failures'] = checkpoint_failures
            _write_json(report_path, payload)

    emit_line(
        'P0-P7 rollout finished: phases={0} failed_phases={1} report={2}'.format(
            len(phases),
            len([name for name, item in phases.items() if not bool(item.get('ok'))]),
            report_path,
        )
    )
    if checkpoint_failures:
        return 1
    return 0 if bool(payload.get('ok')) else 1


def _phase_commands(*, fast: bool) -> List[Dict[str, object]]:
    """Return P0-P7 rollout command sequence."""
    python = sys.executable
    p1_provider_gate = [
        python,
        'scripts/run/run_work_tracking_provider.py',
        '--provider',
        'gitlab',
        '--mcp-profile',
        'gitlab-first',
        '--enforce-single-master',
        '--disallow-adapter-mode',
    ]
    if not fast:
        p1_provider_gate.append('--require-ready')
    p4_docos_step: Dict[str, object] = {
        'phase': 'P4',
        'label': 'docos rollout check lane',
        'command': [
            python,
            '-m',
            'scripts.run.run_docos_rollout',
            '--mode',
            'check',
            '--from',
            'batch-00',
            '--to',
            'batch-06',
            '--continue-on-error',
        ],
    }
    if fast:
        p4_docos_step['expected_exit_codes'] = [0, 1]
    p6_legacy_marker_step = [
        python,
        '-m',
        'scripts.checks.check_no_shims_or_deprecated',
        '--changed-only',
    ]
    if not fast:
        p6_legacy_marker_step = [
            python,
            '-m',
            'scripts.checks.check_no_shims_or_deprecated',
            '--full-scope',
            '--exclude-tests',
        ]
    return [
        {
            'phase': 'P0',
            'label': 'spec delta gate',
            'command': [python, '-m', 'scripts.checks.check_spec_deltas'],
        },
        {
            'phase': 'P0',
            'label': 'docs fast gate',
            'command': [python, '-m', 'scripts.run.run_doc_checks_fast'],
        },
        {
            'phase': 'P0',
            'label': 'compliance report',
            'command': [python, '-m', 'scripts.run.run_compliance_report'],
        },
        {
            'phase': 'P1',
            'label': 'provider boundary gate',
            'command': p1_provider_gate,
        },
        {
            'phase': 'P1',
            'label': 'workspace bootstrap dry-run',
            'command': [
                python,
                'scripts/ops/bootstrap_agentic_team_workspace.py',
                '--mcp-profile',
                'gitlab-first',
                '--work-provider',
                'gitlab',
                '--allow-work-provider-unready',
                '--dry-run',
            ],
        },
        {
            'phase': 'P2',
            'label': 'control-plane lock sentinel',
            'command': [python, 'scripts/checks/check_work_tracking_control_plane_lock.py'],
        },
        {
            'phase': 'P2',
            'label': 'workflow summary contract sentinel',
            'command': [python, 'scripts/checks/check_agentic_workflow_summary_contract.py'],
        },
        {
            'phase': 'P3',
            'label': 'execution boundary policy check',
            'command': [python, 'scripts/checks/check_execution_boundary.py'],
        },
        {
            'phase': 'P3',
            'label': 'host docker-gate rejection sentinel',
            'command': [python, '-m', 'scripts.run.run_ci_pipeline', '--mode', 'fast'],
            'expected_exit_codes': [1],
        },
        p4_docos_step,
        {
            'phase': 'P4',
            'label': 'policy inventory lane',
            'command': [python, '-m', 'scripts.run.run_policy', '--list', '--json'],
        },
        {
            'phase': 'P5',
            'label': 'pipeline contract gate',
            'command': [python, '-m', 'scripts.checks.check_pipeline_specs'],
        },
        {
            'phase': 'P5',
            'label': 'policy ssot guard gate',
            'command': [python, '-m', 'scripts.checks.check_policy_ssot_guard'],
        },
        {
            'phase': 'P6',
            'label': 'legacy marker gate',
            'command': p6_legacy_marker_step,
        },
        {
            'phase': 'P6',
            'label': 'tracked backup residue gate',
            'command': [python, '-m', 'scripts.checks.check_no_backup_artifacts'],
        },
        {
            'phase': 'P7',
            'label': 'policy inventory snapshot',
            'command': [python, '-m', 'scripts.run.run_policy', '--list', '--json'],
        },
        {
            'phase': 'P7',
            'label': 'docs fast lane',
            'command': [python, '-m', 'scripts.run.run_doc_checks_fast'],
        },
    ]


def _phase_status(records: Sequence[Dict[str, object]]) -> Dict[str, Dict[str, object]]:
    """Build per-phase status payload from command records."""
    phases: Dict[str, Dict[str, object]] = {}
    for phase in _PHASE_ORDER:
        phase_rows = [row for row in records if str(row.get('phase')) == phase]
        if not phase_rows:
            continue
        ok = all(bool(row.get('ok')) for row in phase_rows)
        phases[phase] = {
            'ok': ok,
            'status': 'green' if ok else 'red',
            'steps': len(phase_rows),
            'failed_steps': len([row for row in phase_rows if not bool(row.get('ok'))]),
        }
    return phases


def _capture_phase_checkpoints(
    *,
    root: Path,
    phases: Dict[str, Dict[str, object]],
    report_path: Path,
    output_root: str,
) -> List[str]:
    """Capture checkpoint/handoff per executed phase."""
    failures: List[str] = []
    ordered = [phase for phase in _PHASE_ORDER if phase in phases]
    for index, phase in enumerate(ordered):
        phase_payload = phases[phase]
        ok = bool(phase_payload.get('ok'))
        status = 'green' if ok else 'red'
        next_phase = ordered[index + 1] if index + 1 < len(ordered) else ''
        if ok and next_phase:
            next_action = f'advance to {next_phase}'
        elif ok:
            next_action = 'P0-P7 rollout complete'
        else:
            next_action = f'fix {phase} failures and rerun {phase}'
        command = [
            sys.executable,
            'scripts/ops/capture_rollout_checkpoint.py',
            '--phase',
            phase,
            '--status',
            status,
            '--next-action',
            next_action,
            '--evidence-ref',
            report_path.relative_to(root).as_posix(),
            '--spec-ref',
            'docs/ssot/planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md',
            '--spec-ref',
            'docs/ssot/planning/02/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md',
            '--output-root',
            output_root,
            '--handoff-last-step',
            f'{phase} completed with status {status}',
            '--handoff-rollback-hint',
            f'restore previous checkpoint and rerun {phase}',
        ]
        result = run_command(command, cwd=root, check=False, capture_output=True)
        if int(result.returncode) != 0:
            failures.append(f'{phase}: checkpoint capture failed (exit={result.returncode})')
    return failures


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _build_command_env(
    *,
    root: Path,
    env_file: Optional[str],
    no_env_file: bool,
) -> Dict[str, str]:
    """Build process environment for rollout commands."""
    merged = dict(os.environ)
    if no_env_file:
        return merged
    path = resolve_optional_repo_path(root, str(env_file or '').strip())
    if path is None or not path.exists():
        return merged
    try:
        loaded = load_env_file(path)
    except OSError:
        return merged
    for key, value in loaded.items():
        merged[str(key)] = str(value)
    return merged


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
