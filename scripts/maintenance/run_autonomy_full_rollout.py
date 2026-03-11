"""Execute autonomy full stage lanes and emit a consolidated report."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
import time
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
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    fast=False,
    fail_fast=True,
    report_path='var/artifacts/autonomy/autonomy_full_rollout_report.json',
    runtime_matrix_max_attempts=3,
    runtime_matrix_retry_delay_seconds=8.0,
    helper_image_prefetch_max_attempts=5,
    helper_image_prefetch_retry_delay_seconds=10.0,
)
_AUTONOMY_PROJECT_NAME = 'di-effect-autonomy'
_AUTONOMY_COMPOSE_FILE = 'tools/autonomy/docker-compose.autonomy-dev.yml'
_GITLAB_CI_LOCAL_HELPER_IMAGE = 'docker.io/firecow/gitlab-ci-local-util:latest'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run autonomy full stage lanes.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    fast: bool = typer.Option(
        _DEFAULTS.fast,
        '--fast',
        help='Use lighter commands for heavy stages.',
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
    """Run autonomy full rollout command sequence."""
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
    """Execute rollout stages and write report."""
    root = repo_root()
    commands = _stage_commands(fast=bool(args.fast))
    records: List[Dict[str, object]] = []
    for row in commands:
        stage = str(row['stage'])
        label = str(row['label'])
        command = list(row['command'])
        emit_line('Running {0}: {1}'.format(stage, label))
        execution = _run_stage_command_with_retries(row=row, root=root)
        result = execution['result']
        exit_code = int(result.returncode)
        records.append(
            {
                'stage': stage,
                'label': label,
                'command': command,
                'exit_code': exit_code,
                'attempts': int(execution['attempts']),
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
    report_path = resolve_repo_path(root, str(args.report_path))
    _write_json(report_path, payload)
    emit_line(
        'Autonomy full rollout finished: total={0} failed={1} report={2}'.format(
            len(records), len(failed), report_path
        )
    )
    return 0 if not failed else 1


def _stage_commands(*, fast: bool) -> List[Dict[str, object]]:
    """Return autonomy full rollout stage sequence."""
    python = sys.executable
    compose_exec_runtime = [
        'docker',
        'compose',
        '--project-name',
        _AUTONOMY_PROJECT_NAME,
        '-f',
        _AUTONOMY_COMPOSE_FILE,
        'exec',
        '-T',
        'runtime',
    ]
    compose_exec_gate_ci = [
        'docker',
        'compose',
        '--project-name',
        _AUTONOMY_PROJECT_NAME,
        '-f',
        _AUTONOMY_COMPOSE_FILE,
        'exec',
        '-T',
        'gate-ci',
    ]
    runtime_matrix_command = (
        [*compose_exec_runtime, 'autonomy-ci-emulators', 'check']
        if fast
        else [
            *compose_exec_runtime,
            'autonomy-ci-emulators',
            'both',
            '--act-workflow',
            '.config/ci/act.local.matrix.yml',
            '--gitlab-pipeline-file',
            '.config/ci/gitlab-ci.local.matrix.yml',
            '--gitlab-extra-arg',
            '--pull-policy',
            '--gitlab-extra-arg',
            'if-not-present',
        ]
    )
    tox_matrix_command = [*compose_exec_runtime, 'python', '-m', 'tox', '-av']
    ci_parity_pipeline = (
        [
            *compose_exec_gate_ci,
            'python',
            '-m',
            'scripts.run.run_ci_pipeline',
            '--mode',
            'fast',
            '--auto-discover-refactor-opportunities',
            '--auto-discover-skill-opportunities',
        ]
        if fast
        else [
            *compose_exec_gate_ci,
            'python',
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
    convergence_diff_validation = [
        python,
        '-m',
        'scripts.maintenance.run_diff_validation',
        '--run-policy',
        '--run-tests',
        '--changed-only',
        '--tests-fast' if fast else '--tests-full',
    ]
    memory_ingest_command = [
        python,
        '-m',
        'scripts.maintenance.ingest_external_knowledge',
        '--max-sources',
        '5' if fast else '20',
    ]
    base = _base_stage_commands(
        runtime_matrix_command=runtime_matrix_command, tox_matrix_command=tox_matrix_command
    )
    return [
        *base,
        {
            'stage': 'agent_planning',
            'label': 'single-agent scout lane',
            'command': _single_agent_stage_command(python=python, stage='scout', fast=fast),
        },
        {
            'stage': 'agent_planning',
            'label': 'single-agent architect lane',
            'command': _single_agent_stage_command(python=python, stage='architect', fast=fast),
        },
        {
            'stage': 'runtime_hardening',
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
            'stage': 'runtime_hardening',
            'label': 'process lifecycle audit strict',
            'command': [python, '-m', 'scripts.maintenance.audit_process_lifecycle', '--strict'],
        },
        {
            'stage': 'format_governance',
            'label': 'format selection policy check',
            'command': [python, '-m', 'scripts.checks.check_format_selection'],
        },
        {
            'stage': 'format_governance',
            'label': 'governance mapping sync',
            'command': [python, '-m', 'scripts.generate.generate_governance_mapping'],
        },
        {
            'stage': 'format_governance',
            'label': 'governance scorecard update',
            'command': [python, '-m', 'scripts.maintenance.generate_governance_scorecard'],
        },
        {
            'stage': 'format_governance',
            'label': 'shim and deprecated surface check',
            'command': [python, '-m', 'scripts.checks.check_no_shims_or_deprecated'],
        },
        {
            'stage': 'ci_parity',
            'label': 'py36 compatibility fast gate',
            'command': [python, '-m', 'scripts.checks.check_py36_compat', '--changed-only'],
        },
        {
            'stage': 'ci_parity',
            'label': 'ci pipeline parity lane',
            'command': ci_parity_pipeline,
        },
        {
            'stage': 'memory_learning',
            'label': 'ingest external knowledge',
            'command': memory_ingest_command,
        },
        {
            'stage': 'memory_learning',
            'label': 'maintain autonomy memory',
            'command': [python, '-m', 'scripts.maintenance.maintain_autonomy_memory'],
        },
        {
            'stage': 'memory_learning',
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
            'stage': 'task_sync',
            'label': 'sync refactor tasks',
            'command': [
                python,
                '-m',
                'scripts.maintenance.sync_refactor_opportunity_tasks',
                '--apply',
            ],
        },
        {
            'stage': 'task_sync',
            'label': 'sync skill evolution tasks',
            'command': [python, '-m', 'scripts.maintenance.sync_skill_evolution_tasks', '--apply'],
        },
        {
            'stage': 'convergence',
            'label': 'convergence diff validation',
            'command': convergence_diff_validation,
        },
        {
            'stage': 'convergence',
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
            'stage': 'convergence',
            'label': 'final policy gate',
            'command': [python, '-m', 'scripts.run.run_policy'],
        },
    ]


def _base_stage_commands(
    *, runtime_matrix_command: Sequence[str], tox_matrix_command: Sequence[str]
) -> List[Dict[str, object]]:
    """Return shared autonomy foundation command set."""
    python = sys.executable
    return [
        {
            'stage': 'baseline',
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
            'stage': 'opportunity_discovery',
            'label': 'discover refactor opportunities',
            'command': [python, '-m', 'scripts.maintenance.discover_refactor_opportunities'],
        },
        {
            'stage': 'opportunity_discovery',
            'label': 'discover skill opportunities',
            'command': [python, '-m', 'scripts.maintenance.discover_skill_opportunities'],
        },
        {
            'stage': 'refactor_sync',
            'label': 'sync refactor tasks',
            'command': [
                python,
                '-m',
                'scripts.maintenance.sync_refactor_opportunity_tasks',
                '--apply',
            ],
        },
        {
            'stage': 'architecture',
            'label': 'build repo graph index',
            'command': [python, '-m', 'scripts.maintenance.build_repo_graph_index'],
        },
        {
            'stage': 'architecture',
            'label': 'generate abstraction recommendations',
            'command': [python, '-m', 'scripts.maintenance.generate_abstraction_recommendations'],
        },
        {
            'stage': 'runtime_matrix',
            'label': 'prefetch gitlab-ci-local helper image',
            'command': [
                'docker',
                'compose',
                '--project-name',
                _AUTONOMY_PROJECT_NAME,
                '-f',
                _AUTONOMY_COMPOSE_FILE,
                'exec',
                '-T',
                'runtime',
                'docker',
                'pull',
                _GITLAB_CI_LOCAL_HELPER_IMAGE,
            ],
            'max_attempts': int(_DEFAULTS.helper_image_prefetch_max_attempts),
            'retry_delay_seconds': float(_DEFAULTS.helper_image_prefetch_retry_delay_seconds),
            'retry_on_substrings': [
                'failed to resolve reference',
                'context deadline exceeded',
                'i/o timeout',
                'tls handshake timeout',
                'connection reset by peer',
                'net/http: request canceled',
                'connectex timeout',
            ],
        },
        {
            'stage': 'runtime_matrix',
            'label': 'run CI emulators matrix',
            'command': list(runtime_matrix_command),
            'max_attempts': int(_DEFAULTS.runtime_matrix_max_attempts),
            'retry_delay_seconds': float(_DEFAULTS.runtime_matrix_retry_delay_seconds),
            'retry_on_substrings': [
                'failed to resolve reference',
                'connectex timeout',
                'context deadline exceeded',
                'i/o timeout',
                'tls handshake timeout',
                'connection reset by peer',
                'error pulling image',
                'net/http: request canceled',
                'actions-setup-python@v5/.gitignore: no such file or directory',
            ],
        },
        {
            'stage': 'runtime_matrix',
            'label': 'run tox docker matrix',
            'command': list(tox_matrix_command),
        },
        {
            'stage': 'learning_loop',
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
            'stage': 'learning_loop',
            'label': 'sync skill evolution tasks',
            'command': [python, '-m', 'scripts.maintenance.sync_skill_evolution_tasks', '--apply'],
        },
        {
            'stage': 'governance_consistency',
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
            'stage': 'governance_consistency',
            'label': 'section header scaffolding (changed)',
            'command': [
                python,
                '-m',
                'scripts.maintenance.scaffold_section_headers',
                '--changed-only',
            ],
        },
        {
            'stage': 'governance_consistency',
            'label': 'governance weekly report',
            'command': [
                python,
                '-m',
                'scripts.maintenance.generate_governance_weekly_report',
            ],
        },
        {
            'stage': 'governance_consistency',
            'label': 'governance scorecard report',
            'command': [
                python,
                '-m',
                'scripts.maintenance.generate_governance_scorecard',
            ],
        },
        {
            'stage': 'governance_consistency',
            'label': 'policy gate',
            'command': [python, '-m', 'scripts.run.run_policy'],
        },
    ]


def _single_agent_stage_command(*, python: str, stage: str, fast: bool) -> List[str]:
    """Build single-agent role command."""
    return [
        python,
        '-m',
        'scripts.maintenance.run_single_agent_orchestrator',
        '--profile',
        'daily' if fast else 'weekly',
        '--stage',
        stage,
        '--verify-mode',
        'fast' if fast else 'full',
    ]


def _run_stage_command_with_retries(*, row: Dict[str, object], root: Path) -> Dict[str, object]:
    """Run one stage command with bounded retries for transient failures."""
    command = list(row['command'])
    max_attempts = max(1, int(row.get('max_attempts', 1)))
    retry_delay_seconds = max(0.0, float(row.get('retry_delay_seconds', 0.0)))
    retry_on_substrings = [
        str(item).strip().lower()
        for item in list(row.get('retry_on_substrings', []))
        if str(item).strip()
    ]

    attempt_count = 0
    result = None
    for attempt in range(1, max_attempts + 1):
        attempt_count = attempt
        result = run_command(command, cwd=root, capture_output=True, check=False)
        exit_code = int(result.returncode)
        if exit_code == 0:
            break
        if attempt >= max_attempts:
            break
        if not _should_retry_failure(
            stdout=str(result.stdout or ''),
            stderr=str(result.stderr or ''),
            retry_on_substrings=retry_on_substrings,
        ):
            break
        emit_line(
            'Transient runtime-matrix failure detected; retrying {0}/{1} after {2:.1f}s.'.format(
                attempt + 1,
                max_attempts,
                retry_delay_seconds,
            )
        )
        if retry_delay_seconds > 0:
            time.sleep(retry_delay_seconds)

    if result is None:
        result = run_command(command, cwd=root, capture_output=True, check=False)
        attempt_count = 1
    return {'result': result, 'attempts': attempt_count}


def _should_retry_failure(
    *,
    stdout: str,
    stderr: str,
    retry_on_substrings: Sequence[str],
) -> bool:
    """Return True when failure output matches configured transient patterns."""
    if not retry_on_substrings:
        return False
    haystack = '{0}\n{1}'.format(stdout, stderr).lower()
    return any(pattern in haystack for pattern in retry_on_substrings)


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
