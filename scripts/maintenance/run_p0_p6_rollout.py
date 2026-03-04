"""Execute the P0-P6 autonomy rollout lanes and emit a consolidated report."""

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
from typing import Optional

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
    report_path='var/artifacts/autonomy/p0_p6_rollout_report.json',
)
_AUTONOMY_PROJECT_NAME = 'di-effect-autonomy'
_AUTONOMY_COMPOSE_FILE = 'tools/autonomy/docker-compose.autonomy-dev.yml'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run P0-P6 rollout phases.', add_completion=False)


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
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run P0-P6 rollout command sequence."""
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
        result = run_command(
            command,
            cwd=root,
            capture_output=True,
            check=False,
        )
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
        'P0-P6 rollout finished: total={0} failed={1} report={2}'.format(
            len(records),
            len(failed),
            report_path,
        )
    )
    return 0 if not failed else 1


def _phase_commands(*, fast: bool) -> List[Dict[str, object]]:
    """Return rollout command sequence."""
    python = sys.executable
    p4_matrix_command = (
        [
            'docker',
            'compose',
            '--project-name',
            _AUTONOMY_PROJECT_NAME,
            '-f',
            _AUTONOMY_COMPOSE_FILE,
            'exec',
            '-T',
            'autonomy-runtime',
            'autonomy-ci-emulators',
            'check',
        ]
        if fast
        else [
            'docker',
            'compose',
            '--project-name',
            _AUTONOMY_PROJECT_NAME,
            '-f',
            _AUTONOMY_COMPOSE_FILE,
            'exec',
            '-T',
            'autonomy-runtime',
            'autonomy-ci-emulators',
            'both',
            '--act-workflow',
            '.config/ci/act.local.matrix.yml',
            '--gitlab-pipeline-file',
            '.config/ci/gitlab-ci.local.matrix.yml',
        ]
    )
    p4_tox_command = (
        [
            python,
            '-m',
            'scripts.run.run_tox_docker_matrix',
            '--allow-partial-set',
            '--versions',
            '3.12',
        ]
        if fast
        else [python, '-m', 'scripts.run.run_tox_docker_matrix']
    )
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
            'command': p4_matrix_command,
        },
        {
            'phase': 'P4',
            'label': 'run tox docker matrix',
            'command': p4_tox_command,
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
            'label': 'policy gate',
            'command': [python, '-m', 'scripts.run.run_policy'],
        },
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
