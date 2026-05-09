"""Problem-triggered acceptance workflow control.

Responsibility: run trigger-specific acceptance bundles and archive one aggregate report.
Usage: invoke through ``di-effect repo autonomy acceptance problem-triggered``.
Boundary: bundle orchestration and report writing only; concrete checks own their behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from typing_extensions import TypedDict

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.config.loaders.formats.jsonl.append import append_jsonl_mapping
from di_effect_stdlib.runtime.time import utc_now
from di_effect_stdlib.runtime.time import utc_now_token
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.env_file import env_file_option
from di_effect_tooling.cli.runtime_support.contracts.env_file import no_env_file_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.autonomy.artifacts.acceptance import (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_ARCHIVE_DIR,
)
from di_effect_tooling.repo.autonomy.artifacts.acceptance import (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_INDEX_JSONL,
)
from di_effect_tooling.repo.autonomy.artifacts.acceptance import (
    AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_LATEST_JSON,
)
from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.execution.builders import build_policy_cli_command
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.profiles.action import action_profile_table
from di_effect_tooling.repo.runtime.policy.profiles.action import load_action_profile
from di_effect_tooling.repo.runtime.profile_defaults.sources import optional_profile_text
from di_effect_tooling.repo.work_tracking.policy import mcp_profile_for_provider
from di_effect_tooling.repo.work_tracking.providers import default_adapter_provider
from di_effect_tooling.repo.work_tracking.providers import default_master_provider
from di_effect_tooling.work_tracking.runtime.env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from di_effect_tooling.work_tracking.runtime.env import build_work_tracking_env_cli_args

# ============================================================================
# Types and Constants
# ============================================================================

REPORT_SCHEMA_VERSION = 1
TRIGGER_CODE_CHANGE = 'code_change'
TRIGGER_CONTROL_PLANE_RISK = 'control_plane_risk'
TRIGGER_HIGH_RISK = 'high_risk_or_regression'
TRIGGER_CHOICES = (
    TRIGGER_CODE_CHANGE,
    TRIGGER_CONTROL_PLANE_RISK,
    TRIGGER_HIGH_RISK,
)
_ACTION_PROFILE_ID = 'act:run_problem_triggered_acceptance'
_PROFILE = load_action_profile(_ACTION_PROFILE_ID)
_PROFILE_DEFAULTS = action_profile_table(_PROFILE, 'defaults', action_id=_ACTION_PROFILE_ID)
_default_source_provider = (
    optional_profile_text(_PROFILE_DEFAULTS.get('source_provider')) or default_master_provider()
)
_default_target_provider = optional_profile_text(
    _PROFILE_DEFAULTS.get('target_provider')
) or default_adapter_provider(_default_source_provider)
DEFAULTS = RuntimeNamespace(
    trigger=optional_profile_text(_PROFILE_DEFAULTS.get('trigger')) or TRIGGER_CODE_CHANGE,
    source_provider=_default_source_provider,
    target_provider=_default_target_provider,
    continue_on_failure=bool(_PROFILE_DEFAULTS.get('continue_on_failure')),
    env_file=optional_profile_text(_PROFILE_DEFAULTS.get('env_file')) or TOOLS_ENV_LOCAL_REL,
    no_env_file=bool(_PROFILE_DEFAULTS.get('no_env_file')),
    use_mcp_auth_token_fallback=bool(_PROFILE_DEFAULTS.get('use_mcp_auth_token_fallback')),
    run_id=optional_profile_text(_PROFILE_DEFAULTS.get('run_id')),
    output_json=str(
        _PROFILE_DEFAULTS.get('output_json') or AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_LATEST_JSON
    ),
    archive_dir=str(
        _PROFILE_DEFAULTS.get('archive_dir') or AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_ARCHIVE_DIR
    ),
    index_file=str(
        _PROFILE_DEFAULTS.get('index_file') or AUTONOMY_PROBLEM_TRIGGERED_ACCEPTANCE_INDEX_JSONL
    ),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run one problem-triggered acceptance bundle and archive evidence.',
    add_completion=False,
)


@app.command(help='Run one problem-triggered acceptance bundle and archive evidence.')
def run(  # noqa: PLR0913
    ctx: typer.Context,
    trigger: str = typer.Option(
        DEFAULTS.trigger,
        '--trigger',
        help='Trigger type: code_change / control_plane_risk / high_risk_or_regression.',
    ),
    source_provider: str = typer.Option(
        DEFAULTS.source_provider,
        '--source-provider',
        help='Source provider for reconciliation/check bundles.',
    ),
    target_provider: str = typer.Option(
        DEFAULTS.target_provider,
        '--target-provider',
        help='Target provider for reconciliation/check bundles.',
    ),
    continue_on_failure: bool = typer.Option(
        DEFAULTS.continue_on_failure,
        '--continue-on-failure/--fail-fast',
        help='Continue after one failed step.',
    ),
    env_file: Optional[str] = env_file_option(
        default=DEFAULTS.env_file,
        help_text='Dotenv file path for provider environment overlay.',
    ),
    no_env_file: bool = no_env_file_option(
        default=DEFAULTS.no_env_file,
        help_text='Skip dotenv overlay and use process env only.',
    ),
    use_mcp_auth_token_fallback: bool = typer.Option(
        DEFAULTS.use_mcp_auth_token_fallback,
        '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
        help=WORK_TRACKING_MCP_FALLBACK_OPTION_HELP,
    ),
    run_id: Optional[str] = typer.Option(DEFAULTS.run_id, '--run-id', help='Run id override.'),
    output_json: str = typer.Option(DEFAULTS.output_json, '--output-json', help='Latest report.'),
    archive_dir: str = typer.Option(DEFAULTS.archive_dir, '--archive-dir', help='Archive dir.'),
    index_file: str = typer.Option(DEFAULTS.index_file, '--index-file', help='JSONL index.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run trigger-specific acceptance bundle and write report artifacts."""
    return run_local_prepared_command(locals(), runner=run_problem_triggered_acceptance)


# ============================================================================
# Public API
# ============================================================================


def run_problem_triggered_acceptance(args: DynamicValue) -> int:
    """Execute one trigger bundle and archive one aggregate report."""
    trigger = str(args.trigger).strip().lower()
    if trigger not in TRIGGER_CHOICES:
        message = 'trigger must be one of: {}'.format(', '.join(TRIGGER_CHOICES))
        raise typer.BadParameter(message)

    root = repo_root()
    run_id = _safe_id(
        str(getattr(args, 'run_id', '') or '').strip() or utc_now_token(separator='T', suffix='Z')
    )
    output_path = _repo_path(root, str(args.output_json))
    archive_dir = _repo_path(root, str(args.archive_dir))
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / f'problem_triggered_acceptance.{run_id}.json'
    index_path = _repo_path(root, str(args.index_file))
    step_root = archive_dir / run_id
    step_root.mkdir(parents=True, exist_ok=True)

    step_defs = _build_steps(args=args, trigger=trigger, step_root=step_root)
    rows: List[Dict[str, object]] = []
    for step in step_defs:
        command = [str(token) for token in step['command']]
        emit_line('Step: {}'.format(step['name']))
        result = run_command(command, cwd=root, capture_output=True, check=False)
        exit_code = command_exit_code(result)
        row: Dict[str, object] = {
            'name': str(step['name']),
            'command': command,
            'exit_code': exit_code,
            'ok': exit_code in list(step.get('expected_exit_codes', [0])),
            'stdout_tail': _tail(command_stdout(result)),
            'stderr_tail': _tail(command_stderr(result)),
        }
        rows.append(row)
        if not bool(row['ok']) and not bool(args.continue_on_failure):
            break

    failed = [row for row in rows if not bool(row.get('ok'))]
    status = 'pass' if not failed else 'blocked'
    payload = {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at': utc_now(),
        'run_id': run_id,
        'trigger': trigger,
        'inputs': {
            'source_provider': str(args.source_provider),
            'target_provider': str(args.target_provider),
            'continue_on_failure': bool(args.continue_on_failure),
            'env_file': optional_profile_text(getattr(args, 'env_file', None))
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
    write_json_mapping(output_path, payload, ensure_parent=True)
    write_json_mapping(archive_path, payload, ensure_parent=True)
    append_jsonl_mapping(
        index_path,
        {
            'generated_at': payload['generated_at'],
            'run_id': run_id,
            'trigger': trigger,
            'status': status,
            'failed_count': len(failed),
            'latest_output': output_path.relative_to(root).as_posix(),
            'archive_output': archive_path.relative_to(root).as_posix(),
        },
        ensure_parent=True,
    )
    emit_line(
        f'Problem-triggered acceptance: status={status} failed={len(failed)} output={output_path}'
    )
    return 0 if not failed else 1


# ============================================================================
# Private Helpers
# ============================================================================


class _StepDefinition(TypedDict):
    name: str
    command: List[str]
    expected_exit_codes: List[int]


def _build_steps(*, args: DynamicValue, trigger: str, step_root: Path) -> List[_StepDefinition]:
    if trigger == TRIGGER_CODE_CHANGE:
        return [
            {
                'name': 'docs_check_fast',
                'command': build_required_command_plane_tool_command('docs.check.fast'),
                'expected_exit_codes': [0],
            },
            {
                'name': 'policy_fast_changed_only',
                'command': build_policy_cli_command(policy_mode='fast', changed_only=True),
                'expected_exit_codes': [0],
            },
        ]
    if trigger == TRIGGER_CONTROL_PLANE_RISK:
        return [
            {
                'name': 'source_provider_status',
                'command': _provider_status_command(str(args.source_provider), args=args),
                'expected_exit_codes': [0],
            },
            {
                'name': 'target_provider_status',
                'command': _provider_status_command(str(args.target_provider), args=args),
                'expected_exit_codes': [0],
            },
            {
                'name': 'provider_reconcile',
                'command': _reconcile_command(
                    args=args,
                    output_json=(step_root / 'provider_reconcile.json').as_posix(),
                    allow_drift=True,
                ),
                'expected_exit_codes': [0],
            },
        ]
    return [
        {
            'name': 'projection_plan',
            'command': _projection_command(
                args=args,
                output_json=(step_root / 'projection_plan.json').as_posix(),
                apply=False,
            ),
            'expected_exit_codes': [0],
        },
        {
            'name': 'provider_reconcile',
            'command': _reconcile_command(
                args=args,
                output_json=(step_root / 'provider_reconcile.json').as_posix(),
                allow_drift=True,
            ),
            'expected_exit_codes': [0],
        },
    ]


def _provider_status_command(provider: str, *, args: DynamicValue) -> List[str]:
    provider_name = str(provider or '').strip().lower()
    command = build_required_command_plane_tool_command(
        'repo.check.runtime.work-tracking.provider-status'
    )
    command.extend(['--provider', provider_name, '--json-output', '--allow-adapter-mode'])
    profile = str(mcp_profile_for_provider(provider_name) or '').strip()
    if profile:
        command.extend(['--mcp-profile', profile])
    command.extend(_env_cli_args(args))
    return command


def _reconcile_command(*, args: DynamicValue, output_json: str, allow_drift: bool) -> List[str]:
    command = build_required_command_plane_tool_command('repo.workflow.reconcile')
    command.extend(_provider_pair_args(args))
    command.append('--allow-drift' if allow_drift else '--exit-on-drift')
    command.extend(['--output-json', output_json])
    command.extend(_env_cli_args(args))
    return command


def _projection_command(*, args: DynamicValue, output_json: str, apply: bool) -> List[str]:
    command = build_required_command_plane_tool_command('repo.workflow.projection')
    command.extend(_provider_pair_args(args))
    command.append('--apply' if apply else '--dry-run')
    command.extend(['--responsible-agent-id', 'problem-triggered-acceptance'])
    command.extend(['--output-json', output_json])
    command.extend(_env_cli_args(args))
    return command


def _provider_pair_args(args: DynamicValue) -> List[str]:
    return [
        '--source-provider',
        str(getattr(args, 'source_provider', '') or ''),
        '--target-provider',
        str(getattr(args, 'target_provider', '') or ''),
    ]


def _env_cli_args(args: DynamicValue) -> List[str]:
    return build_work_tracking_env_cli_args(
        env_file=optional_profile_text(getattr(args, 'env_file', None)),
        no_env_file=bool(getattr(args, 'no_env_file', False)),
        use_mcp_auth_token_fallback=bool(getattr(args, 'use_mcp_auth_token_fallback', True)),
    )


def _repo_path(root: Path, value: str) -> Path:
    candidate = Path(value)
    return candidate if candidate.is_absolute() else root / candidate


def _next_actions(failed_rows: Sequence[Dict[str, object]]) -> List[str]:
    if not failed_rows:
        return ['Bundle passed. Keep archived report as trigger-response evidence.']
    actions = []
    for row in failed_rows:
        actions.append('Rerun failed step directly: {}'.format(str(row.get('name') or '')))
    actions.append('After fixes, rerun this bundle with the same --trigger.')
    return actions


def _tail(text: str, *, max_lines: int = 40) -> str:
    lines = str(text or '').splitlines()
    if len(lines) <= max_lines:
        return '\n'.join(lines)
    return '\n'.join(lines[-max_lines:])


def _safe_id(raw: str) -> str:
    token = ''.join(ch if ch.isalnum() or ch in {'-', '_'} else '-' for ch in str(raw))
    token = token.strip('-_')
    return token or utc_now_token(separator='T', suffix='Z')


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
