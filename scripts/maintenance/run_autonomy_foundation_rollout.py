"""Execute autonomy foundation stage lanes and emit a consolidated report."""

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
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_FOUNDATION_ROLLOUT_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITY_SYNC_POLICY_JSON
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_compose_metadata import autonomy_gate_image
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_RUN_AUTONOMY_FOUNDATION_ROLLOUT_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/run_autonomy_foundation_rollout.toml')
_PROFILE_PKGDATA_REL = (
    'pkgdata',
    'profiles',
    'automation',
    'run_autonomy_foundation_rollout.toml',
)

_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)

_DEFAULTS = SimpleNamespace(
    fast=bool(_PROFILE['defaults']['fast']),
    fail_fast=bool(_PROFILE['defaults']['fail_fast']),
    ci_emulators_mode=str(_PROFILE['defaults']['ci_emulators_mode']),
    report_path=str(_PROFILE['defaults']['report_path'] or AUTONOMY_FOUNDATION_ROLLOUT_REPORT_JSON),
    runtime_matrix_max_attempts=int(_PROFILE['defaults']['runtime_matrix_max_attempts']),
    runtime_matrix_retry_delay_seconds=float(
        _PROFILE['defaults']['runtime_matrix_retry_delay_seconds']
    ),
)
_AUTONOMY_PROJECT_NAME = AUTONOMY_COMPOSE_PROJECT_NAME
_AUTONOMY_COMPOSE_FILE = AUTONOMY_COMPOSE_REL
_GITLAB_CI_LOCAL_MATRIX_CONCURRENCY = '1'
_AUTONOMY_DOCKER_DOCTOR_TIMEOUT_SECONDS = '180'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run autonomy foundation stage lanes.', add_completion=False)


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
    ci_emulators_mode: str = typer.Option(
        _DEFAULTS.ci_emulators_mode,
        '--ci-emulators-mode',
        help='CI emulator lane mode: check|both.',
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
    """Run autonomy foundation rollout command sequence."""
    args = SimpleNamespace(
        fast=fast,
        fail_fast=fail_fast,
        ci_emulators_mode=ci_emulators_mode,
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
    started_at = time.perf_counter()
    commands = _stage_commands(
        fast=bool(args.fast),
        ci_emulators_mode=str(args.ci_emulators_mode),
    )
    records: List[Dict[str, object]] = []
    for row in commands:
        stage = str(row['stage'])
        label = str(row['label'])
        command = list(row['command'])
        emit_line('Running {0}: {1}'.format(stage, label))
        stage_started_at = time.perf_counter()
        execution = _run_stage_command_with_retries(row=row, root=root)
        result = execution['result']
        exit_code = int(result.returncode)
        stage_duration_seconds = max(0.0, time.perf_counter() - stage_started_at)
        records.append(
            {
                'stage': stage,
                'label': label,
                'command': command,
                'exit_code': exit_code,
                'attempts': int(execution['attempts']),
                'duration_seconds': round(stage_duration_seconds, 3),
                'stdout': str(result.stdout or ''),
                'stderr': str(result.stderr or ''),
            }
        )
        if exit_code != 0 and bool(args.fail_fast):
            break

    failed = [item for item in records if int(item.get('exit_code', 1)) != 0]
    total_duration_seconds = max(0.0, time.perf_counter() - started_at)
    payload = {
        'generated_at': _utc_now(),
        'ok': len(failed) == 0,
        'fast': bool(args.fast),
        'fail_fast': bool(args.fail_fast),
        'ci_emulators_mode': str(args.ci_emulators_mode),
        'total_duration_seconds': round(total_duration_seconds, 3),
        'records': records,
        'failed': failed,
    }
    report_path = resolve_repo_path(root, str(args.report_path))
    _write_json(report_path, payload)
    emit_line(
        'Autonomy foundation rollout finished: total={0} failed={1} report={2}'.format(
            len(records),
            len(failed),
            report_path,
        )
    )
    return 0 if not failed else 1


def _stage_commands(*, fast: bool, ci_emulators_mode: str = 'check') -> List[Dict[str, object]]:
    """Return autonomy foundation rollout stage sequence."""
    mode = str(ci_emulators_mode).strip().lower() or 'check'
    if mode not in {'check', 'both'}:
        message = 'ci_emulators_mode must be one of: check, both'
        raise ValueError(message)

    python = sys.executable
    helper_image = autonomy_gate_image()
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
    runtime_matrix_command = [*compose_exec_runtime, 'autonomy-ci-emulators', 'check']
    if not fast and mode == 'both':
        runtime_matrix_command = [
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
            '--gitlab-extra-arg',
            '--helper-image',
            '--gitlab-extra-arg',
            helper_image,
            '--gitlab-extra-arg',
            '--concurrency',
            '--gitlab-extra-arg',
            _GITLAB_CI_LOCAL_MATRIX_CONCURRENCY,
        ]
    tox_matrix_command = [*compose_exec_runtime, 'python', '-m', 'tox', '-av']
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
                '--docker-timeout-seconds',
                _AUTONOMY_DOCKER_DOCTOR_TIMEOUT_SECONDS,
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
                '--policy-json',
                REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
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
            'label': 'verify gitlab-ci-local helper image availability',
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
                'image',
                'inspect',
                helper_image,
            ],
        },
        {
            'stage': 'runtime_matrix',
            'label': 'run CI emulators gate',
            'command': runtime_matrix_command,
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
            'command': tox_matrix_command,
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
            'stage': 'learning_loop',
            'label': 'tune refactor opportunity weights',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_refactor_opportunity_weights',
                '--profile',
                'unattended',
            ],
        },
        {
            'stage': 'learning_loop',
            'label': 'tune refactor sync policy',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_refactor_sync_policy',
                '--profile',
                'unattended',
            ],
        },
        {
            'stage': 'learning_loop',
            'label': 'sync skill evolution tasks',
            'command': [
                python,
                '-m',
                'scripts.maintenance.sync_skill_evolution_tasks',
                '--apply',
                '--policy-json',
                SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
            ],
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
            'label': 'cleanup gitlab-ci-local transient builds',
            'command': [
                python,
                '-c',
                ("import shutil; shutil.rmtree('.gitlab-ci-local/builds', ignore_errors=True)"),
            ],
        },
        {
            'stage': 'governance_consistency',
            'label': 'policy gate',
            'command': _policy_gate_command(python=python, fast=bool(fast)),
        },
    ]


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _policy_gate_command(*, python: str, fast: bool) -> List[str]:
    """Build policy-gate command for requested strictness."""
    command = [python, '-m', 'scripts.run.run_policy']
    if fast:
        command.append('--fast')
    return command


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
