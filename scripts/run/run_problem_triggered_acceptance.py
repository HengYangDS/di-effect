#!/usr/bin/env python
"""Run one unified problem-triggered acceptance bundle."""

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
from typing import Sequence

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.autonomy_defaults import (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_ARCHIVE_DIR,
)
from di_effect_tooling.repo.autonomy_defaults import (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_INDEX_NDJSON,
)
from di_effect_tooling.repo.autonomy_defaults import (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_LATEST_JSON,
)
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.repo.work_tracking_policy import mcp_profile_for_provider
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from di_effect_tooling.work_tracking.runtime_env import build_work_tracking_env_cli_args
from di_effect_tooling.work_tracking.runtime_env import build_work_tracking_env_file_cli_args

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
REPORT_SCHEMA_VERSION = 1
TRIGGER_CODE_CHANGE = 'code_change'
TRIGGER_CONTROL_PLANE_RISK = 'control_plane_risk'
TRIGGER_HIGH_RISK = 'high_risk_or_regression'
TRIGGER_CHOICES = (
    TRIGGER_CODE_CHANGE,
    TRIGGER_CONTROL_PLANE_RISK,
    TRIGGER_HIGH_RISK,
)
_PROFILE_ENV = 'DI_EFFECT_RUN_PROBLEM_TRIGGERED_ACCEPTANCE_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/problem_triggered_acceptance.toml')
_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'automation', 'problem_triggered_acceptance.toml')

_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)


def _optional_profile_text(value: object) -> Optional[str]:
    """Normalize one profile string field to ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


_default_source_provider = (
    _optional_profile_text(_PROFILE['defaults']['source_provider']) or default_master_provider()
)
_default_target_provider = _optional_profile_text(
    _PROFILE['defaults']['target_provider']
) or default_adapter_provider(_default_source_provider)

_DEFAULTS = SimpleNamespace(
    trigger=_optional_profile_text(_PROFILE['defaults']['trigger']) or TRIGGER_CODE_CHANGE,
    source_provider=_default_source_provider,
    target_provider=_default_target_provider,
    continue_on_failure=bool(_PROFILE['defaults']['continue_on_failure']),
    env_file=_optional_profile_text(_PROFILE['defaults']['env_file']) or TOOLS_ENV_LOCAL_REL,
    no_env_file=bool(_PROFILE['defaults']['no_env_file']),
    use_mcp_auth_token_fallback=bool(_PROFILE['defaults']['use_mcp_auth_token_fallback']),
    run_id=_optional_profile_text(_PROFILE['defaults']['run_id']),
    output_json=str(
        _PROFILE['defaults']['output_json'] or AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_LATEST_JSON
    ),
    archive_dir=str(
        _PROFILE['defaults']['archive_dir'] or AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_ARCHIVE_DIR
    ),
    index_file=str(
        _PROFILE['defaults']['index_file'] or AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_INDEX_NDJSON
    ),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run one problem-triggered acceptance bundle and archive evidence.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    trigger: str = typer.Option(
        _DEFAULTS.trigger,
        '--trigger',
        help='Trigger type: code_change / control_plane_risk / high_risk_or_regression.',
    ),
    source_provider: str = typer.Option(
        _DEFAULTS.source_provider,
        '--source-provider',
        help='Source provider for reconciliation/check bundles.',
    ),
    target_provider: str = typer.Option(
        _DEFAULTS.target_provider,
        '--target-provider',
        help='Target provider for reconciliation/check bundles.',
    ),
    continue_on_failure: bool = typer.Option(
        _DEFAULTS.continue_on_failure,
        '--continue-on-failure/--fail-fast',
        help='Continue executing remaining steps after one step fails.',
    ),
    env_file: Optional[str] = typer.Option(
        _DEFAULTS.env_file,
        '--env-file',
        help='Dotenv file path for provider environment overlay.',
    ),
    no_env_file: bool = typer.Option(
        _DEFAULTS.no_env_file,
        '--no-env-file',
        help='Skip dotenv overlay and use process env only.',
    ),
    use_mcp_auth_token_fallback: bool = typer.Option(
        _DEFAULTS.use_mcp_auth_token_fallback,
        '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
        help=WORK_TRACKING_MCP_FALLBACK_OPTION_HELP,
    ),
    run_id: Optional[str] = typer.Option(
        _DEFAULTS.run_id,
        '--run-id',
        help='Optional run id override (default: UTC timestamp).',
    ),
    output_json: str = typer.Option(
        _DEFAULTS.output_json,
        '--output-json',
        help='Stable latest acceptance report path.',
    ),
    archive_dir: str = typer.Option(
        _DEFAULTS.archive_dir,
        '--archive-dir',
        help='Archive directory for timestamped acceptance reports.',
    ),
    index_file: str = typer.Option(
        _DEFAULTS.index_file,
        '--index-file',
        help='Append-only NDJSON index path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run trigger-specific acceptance bundle and write report artifacts."""
    args = SimpleNamespace(
        trigger=trigger,
        source_provider=source_provider,
        target_provider=target_provider,
        continue_on_failure=continue_on_failure,
        env_file=env_file,
        no_env_file=no_env_file,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
        run_id=run_id,
        output_json=output_json,
        archive_dir=archive_dir,
        index_file=index_file,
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
    """Execute one trigger bundle and archive one aggregate report."""
    trigger = str(args.trigger).strip().lower()
    if trigger not in TRIGGER_CHOICES:
        message = 'trigger must be one of: {0}'.format(', '.join(TRIGGER_CHOICES))
        raise typer.BadParameter(message)

    root = repo_root()
    run_id = _safe_id(str(getattr(args, 'run_id', '') or '').strip() or _utc_stamp())
    output_path = root / str(args.output_json)
    archive_dir = root / str(args.archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / 'problem_triggered_acceptance.{0}.json'.format(run_id)
    index_path = root / str(args.index_file)
    step_root = archive_dir / run_id
    step_root.mkdir(parents=True, exist_ok=True)

    step_defs = _build_steps(args=args, trigger=trigger, step_root=step_root)
    rows: List[Dict[str, object]] = []
    for step in step_defs:
        command = [str(token) for token in step['command']]
        emit_line('Step: {0}'.format(step['name']))
        result = run_command(
            command,
            cwd=root,
            capture_output=True,
            check=False,
        )
        exit_code = int(result.returncode)
        row = {
            'name': str(step['name']),
            'command': command,
            'exit_code': exit_code,
            'ok': exit_code in list(step.get('expected_exit_codes', [0])),
            'stdout_tail': _tail(str(result.stdout or '')),
            'stderr_tail': _tail(str(result.stderr or '')),
        }
        rows.append(row)
        if not bool(row['ok']) and not bool(args.continue_on_failure):
            break

    failed = [row for row in rows if not bool(row.get('ok'))]
    status = 'pass' if not failed else 'blocked'
    payload = {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at': _utc_now(),
        'run_id': run_id,
        'trigger': trigger,
        'inputs': {
            'source_provider': str(args.source_provider),
            'target_provider': str(args.target_provider),
            'continue_on_failure': bool(args.continue_on_failure),
            'env_file': _optional_profile_text(getattr(args, 'env_file', None))
            or TOOLS_ENV_LOCAL_REL,
            'no_env_file': bool(args.no_env_file),
            'use_mcp_auth_token_fallback': bool(args.use_mcp_auth_token_fallback),
        },
        'steps': rows,
        'summary': {
            'status': status,
            'step_count': len(rows),
            'failed_count': len(failed),
            'failed_steps': [str(row.get('name') or '') for row in failed],
        },
        'next_actions': _next_actions(failed),
    }

    report_text = json.dumps(payload, indent=2, ensure_ascii=True) + '\n'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(output_path, report_text, encoding='utf-8', newline='\n')
    write_text(archive_path, report_text, encoding='utf-8', newline='\n')

    index_entry = {
        'generated_at': payload['generated_at'],
        'run_id': run_id,
        'trigger': trigger,
        'status': status,
        'failed_count': len(failed),
        'latest_output': output_path.relative_to(root).as_posix(),
        'archive_output': archive_path.relative_to(root).as_posix(),
    }
    index_path.parent.mkdir(parents=True, exist_ok=True)
    with index_path.open('a', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(index_entry, ensure_ascii=True) + '\n')

    emit_line(
        'Problem-triggered acceptance: status={0} failed={1} output={2}'.format(
            status,
            len(failed),
            output_path,
        )
    )
    return 0 if not failed else 1


def _build_steps(
    *,
    args: SimpleNamespace,
    trigger: str,
    step_root: Path,
) -> List[Dict[str, object]]:
    """Build command matrix by trigger type."""
    python = sys.executable
    source_provider = str(args.source_provider)
    target_provider = str(args.target_provider)
    env_args = build_work_tracking_env_cli_args(
        env_file=_optional_profile_text(getattr(args, 'env_file', None)),
        no_env_file=bool(args.no_env_file),
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
    )
    mcp_profile = mcp_profile_for_provider(source_provider)

    if trigger == TRIGGER_CODE_CHANGE:
        return [
            {
                'name': 'doc_checks_fast',
                'command': [python, '-m', 'scripts.run.run_doc_checks_fast'],
                'expected_exit_codes': [0],
            },
            {
                'name': 'policy_fast_changed_only',
                'command': [
                    python,
                    '-m',
                    'scripts.run.run_policy',
                    '--mode',
                    'fast',
                    '--changed-only',
                ],
                'expected_exit_codes': [0],
            },
        ]

    if trigger == TRIGGER_CONTROL_PLANE_RISK:
        return [
            {
                'name': 'cutover_dry_run_plan',
                'command': [
                    python,
                    '-m',
                    'scripts.run.run_work_tracking_cutover_dry_run',
                    '--profile',
                    mcp_profile,
                    '--stage',
                    'plan',
                    '--source-provider',
                    source_provider,
                    '--target-provider',
                    target_provider,
                    '--mirror-dry-run',
                    '--allow-reconcile-drift',
                    '--no-check-live',
                    '--output-json',
                    (step_root / 'cutover_dry_run.plan.json').as_posix(),
                    *env_args,
                ],
                'expected_exit_codes': [0],
            },
            {
                'name': 'master_switch_drill',
                'command': [
                    python,
                    '-m',
                    'scripts.run.run_work_tracking_master_switch_drill',
                    '--primary-provider',
                    source_provider,
                    '--secondary-provider',
                    target_provider,
                    '--mirror-dry-run',
                    '--run-cutover-dry-run',
                    '--cutover-stage',
                    'release',
                    '--cutover-no-check-live',
                    '--cutover-strict-readiness',
                    '--output-json',
                    (step_root / 'master_switch_drill.json').as_posix(),
                    '--artifact-dir',
                    (step_root / 'master_switch_artifacts').as_posix(),
                    *env_args,
                ],
                'expected_exit_codes': [0],
            },
            {
                'name': 'dual_track_reconcile',
                'command': [
                    python,
                    '-m',
                    'scripts.run.run_work_tracking_dual_track_reconcile',
                    '--source-provider',
                    source_provider,
                    '--target-provider',
                    target_provider,
                    '--allow-drift',
                    '--output-json',
                    (step_root / 'dual_track_reconcile.json').as_posix(),
                    *env_args,
                ],
                'expected_exit_codes': [0],
            },
        ]

    return [
        {
            'name': 'ops_cycle',
            'command': [
                python,
                '-m',
                'scripts.run.run_work_tracking_ops_cycle',
                '--source-provider',
                source_provider,
                '--target-provider',
                target_provider,
                '--run-master-switch-snapshot',
                '--daily-allow-drift',
                '--run-id',
                _safe_id(step_root.name),
                '--output-json',
                (step_root / 'ops_cycle.latest.json').as_posix(),
                '--archive-dir',
                (step_root / 'ops_cycle_archive').as_posix(),
                '--index-file',
                (step_root / 'ops_cycle.index.ndjson').as_posix(),
                *env_args,
            ],
            'expected_exit_codes': [0],
        },
        {
            'name': 'stability_window',
            'command': [
                python,
                '-m',
                'scripts.run.run_work_tracking_stability_window',
                '--source-provider',
                source_provider,
                '--target-provider',
                target_provider,
                '--run-daily-reconcile',
                '--required-runs',
                '5',
                '--max-allowed-drift',
                '0',
                '--require-ok-status',
                '--daily-allow-drift',
                '--run-id',
                _safe_id(step_root.name),
                '--output-json',
                (step_root / 'stability_window.latest.json').as_posix(),
                '--archive-dir',
                (step_root / 'stability_window_archive').as_posix(),
                '--report-index-file',
                (step_root / 'stability_window.index.ndjson').as_posix(),
                *env_args,
            ],
            'expected_exit_codes': [0],
        },
        {
            'name': 'cutover_stage_rollout',
            'command': [
                python,
                '-m',
                'scripts.maintenance.run_cutover_stage_rollout',
                '--fast',
                '--keep-going',
                '--capture-checkpoints',
                '--report-path',
                (step_root / 'cutover_stage_rollout.json').as_posix(),
                *build_work_tracking_env_file_cli_args(
                    env_file=_optional_profile_text(getattr(args, 'env_file', None)),
                    no_env_file=bool(args.no_env_file),
                ),
            ],
            'expected_exit_codes': [0],
        },
    ]


def _next_actions(failed_rows: Sequence[Dict[str, object]]) -> List[str]:
    """Build actionable next steps from failed rows."""
    if not failed_rows:
        return ['Bundle passed. Keep archived report as trigger-response evidence.']
    actions: List[str] = []
    for row in failed_rows:
        name = str(row.get('name') or '').strip()
        actions.append('Rerun failed step directly: {0}'.format(name))
    actions.append('After fixes, rerun this bundle with the same --trigger.')
    return actions


def _tail(text: str, *, max_lines: int = 40) -> str:
    """Return tail text with bounded lines."""
    lines = str(text or '').splitlines()
    if len(lines) <= max_lines:
        return '\n'.join(lines)
    return '\n'.join(lines[-max_lines:])


def _safe_id(raw: str) -> str:
    """Normalize one run id token."""
    token = ''.join(ch if ch.isalnum() or ch in {'-', '_'} else '-' for ch in str(raw))
    token = token.strip('-_')
    return token or _utc_stamp()


def _utc_stamp() -> str:
    """Return compact UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')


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
