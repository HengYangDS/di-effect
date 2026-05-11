"""Single-agent autonomy cycle command.

Responsibility: materialize one governed single-agent cycle envelope for automation lanes.
Usage: ``di-effect repo autonomy single-agent --stage architect --dry-run``.
Boundary: command lifecycle evidence only; external schedulers and mutating role execution stay in
dedicated workflow lanes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import FrozenSet
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.config.loaders.formats.jsonl.append import append_jsonl_mapping
from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.autonomy.artifacts.cycle import AUTONOMY_EVENTS_JSONL
from di_effect_tooling.repo.autonomy.artifacts.cycle import AUTONOMY_LATEST_CYCLE_JSON
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_VALID_STAGES = frozenset({'full', 'scout', 'architect', 'executor', 'verifier', 'governor'})
_VALID_VERIFY_MODES = frozenset({'none', 'fast', 'full'})
_VALID_EXECUTOR_MODES = frozenset({'full', 'scheduled'})

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run one governed single-agent autonomy cycle.', add_completion=False)


@app.command(name='run')
def command(  # noqa: PLR0913 - stable public CLI surface
    ctx: typer.Context,
    stage: str = typer.Option('full', '--stage', help='Cycle stage to materialize.'),
    profile: str = typer.Option('daily', '--profile', help='Automation profile token.'),
    verify_mode: str = typer.Option('fast', '--verify-mode', help='Verification mode.'),
    executor_mode: str = typer.Option('full', '--executor-mode', help='Executor mode.'),
    invocation_trigger: str = typer.Option('manual', '--invocation-trigger', help='Trigger token.'),
    invocation_reason: str = typer.Option('', '--invocation-reason', help='Reason token.'),
    enable_opportunity_discovery: bool = typer.Option(
        False,
        '--enable-opportunity-discovery/--disable-opportunity-discovery',
        help='Record whether opportunity discovery participates in this cycle.',
    ),
    disable_scout_role: bool = typer.Option(
        False, '--disable-scout-role', help='Disable scout role.'
    ),
    disable_curator_role: bool = typer.Option(
        False,
        '--disable-curator-role',
        help='Disable curator role.',
    ),
    continue_on_failure: bool = typer.Option(
        False,
        '--continue-on-failure/--fail-fast',
        help='Record failure continuation policy.',
    ),
    commit: bool = typer.Option(False, '--commit/--no-commit', help='Record commit intent.'),
    dry_run: bool = dry_run_option(help_text='Plan without mutating role execution.'),
    report_path: str = typer.Option(
        AUTONOMY_LATEST_CYCLE_JSON,
        '--report-path',
        help='Cycle report path.',
    ),
    events_log_path: str = typer.Option(
        AUTONOMY_EVENTS_JSONL,
        '--events-log-path',
        help='Cycle event log path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run one governed single-agent autonomy cycle."""
    return run_local_prepared_command(locals(), runner=run)


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Materialize one single-agent cycle report and event row."""
    root = repo_root()
    payload = _build_cycle_payload(args)
    report_path = _repo_path(root, str(args.report_path))
    events_path = _repo_path(root, str(args.events_log_path))
    _write_json(report_path, payload)
    _append_event(events_path, payload)
    emit_line(f'Single-agent cycle report: {report_path}')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _build_cycle_payload(args: DynamicValue) -> Dict[str, object]:
    stage = _validate_token(str(args.stage), allowed=_VALID_STAGES, field='stage')
    verify_mode = _validate_token(
        str(args.verify_mode),
        allowed=_VALID_VERIFY_MODES,
        field='verify_mode',
    )
    executor_mode = _validate_token(
        str(args.executor_mode),
        allowed=_VALID_EXECUTOR_MODES,
        field='executor_mode',
    )
    return {
        'command': build_command_plane_tool_text('repo.autonomy.single-agent'),
        'status': 'planned' if bool(args.dry_run) else 'materialized',
        'generated_at': utc_now_iso(),
        'stage': stage,
        'profile': _normalize_token(str(args.profile), default='daily'),
        'verify_mode': verify_mode,
        'executor_mode': executor_mode,
        'invocation': {
            'trigger': _normalize_token(str(args.invocation_trigger), default='manual'),
            'reason': str(args.invocation_reason or '').strip(),
        },
        'roles': {
            'opportunity_discovery': bool(args.enable_opportunity_discovery),
            'scout_enabled': not bool(args.disable_scout_role),
            'curator_enabled': not bool(args.disable_curator_role),
        },
        'policy': {
            'continue_on_failure': bool(args.continue_on_failure),
            'commit': bool(args.commit),
            'dry_run': bool(args.dry_run),
        },
    }


def _validate_token(value: str, *, allowed: FrozenSet[str], field: str) -> str:
    normalized = _normalize_token(value, default='')
    if normalized in allowed:
        return normalized
    message = '{} must be one of: {}'.format(field, ', '.join(sorted(allowed)))
    raise typer.BadParameter(message)


def _normalize_token(value: str, *, default: str) -> str:
    normalized = str(value or '').strip().lower()
    return normalized or default


def _repo_path(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    write_json_document(
        path,
        payload,
        ensure_ascii=True,
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )


def _append_event(path: Path, payload: Dict[str, object]) -> None:
    append_jsonl_mapping(
        path,
        {'event': 'single_agent.cycle', **payload},
        ensure_ascii=True,
        sort_keys=True,
        ensure_parent=True,
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
