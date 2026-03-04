"""Check and clean legacy host runtime residues (Windows/local scheduler/startup)."""

# ============================================================================
# Imports
# ============================================================================

import json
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
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from scripts.maintenance import install_local_scheduler_startup
from scripts.maintenance import manage_autonomy_service
from scripts.maintenance import manage_local_scheduler
from scripts.maintenance import schedule_autonomous_evolve

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    apply=False,
    strict=True,
    report_path='var/artifacts/autonomy/legacy_host_runtime_cleanup.json',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check and optionally clean legacy host runtime residues.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(
        _DEFAULTS.apply,
        '--apply',
        help='Apply cleanup actions.',
    ),
    strict: bool = typer.Option(
        _DEFAULTS.strict,
        '--strict/--no-strict',
        help='Fail check mode when residues are detected.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Output report path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run legacy host runtime cleanup flow."""
    args = SimpleNamespace(
        apply=apply,
        strict=strict,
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
    """Execute check/cleanup flow."""
    root = repo_root()
    mode = 'apply' if bool(args.apply) else 'check'
    before = _collect_state()
    actions: List[Dict[str, object]] = []
    if mode == 'apply':
        actions.append(_run_manage_local_scheduler_action('stop'))
        actions.append(_run_manage_local_scheduler_action('reap-orphans'))
        actions.append(_run_schedule_legacy_remove())
        actions.append(_run_startup_remove())
    after = _collect_state()
    has_residue = _has_residue(after)
    payload = {
        'generated_at': _utc_now(),
        'mode': mode,
        'strict': bool(args.strict),
        'before': before,
        'actions': actions,
        'after': after,
        'has_residue': has_residue,
    }
    report_path = _resolve_path(root, str(args.report_path))
    _write_json(report_path, payload)
    emit_line(
        'Legacy host runtime cleanup mode={0} residue={1} report={2}'.format(
            mode,
            has_residue,
            report_path,
        )
    )
    if mode == 'apply':
        if has_residue:
            return 1
        return 0
    return 1 if bool(args.strict) and has_residue else 0


def _collect_state() -> Dict[str, object]:
    """Collect host runtime residue state."""
    status = manage_local_scheduler._collect_status(  # noqa: SLF001
        lock_path=manage_local_scheduler._resolve_path(  # noqa: SLF001
            repo_root(),
            str(manage_local_scheduler._DEFAULTS.lock_path),  # noqa: SLF001
        ),
        stop_signal_path=manage_local_scheduler._resolve_path(  # noqa: SLF001
            repo_root(),
            str(manage_local_scheduler._DEFAULTS.stop_signal_path),  # noqa: SLF001
        ),
        heartbeat_path=manage_local_scheduler._resolve_path(  # noqa: SLF001
            repo_root(),
            str(manage_local_scheduler._DEFAULTS.heartbeat_path),  # noqa: SLF001
        ),
        state_path=manage_local_scheduler._resolve_path(  # noqa: SLF001
            repo_root(),
            str(manage_local_scheduler._DEFAULTS.state_path),  # noqa: SLF001
        ),
        scheduler_module=str(manage_local_scheduler._DEFAULTS.scheduler_module),  # noqa: SLF001
        max_heartbeat_age_seconds=int(manage_local_scheduler._DEFAULTS.max_heartbeat_age_seconds),  # noqa: SLF001
    )
    legacy_tasks = manage_autonomy_service._inspect_legacy_windows_scheduler_tasks()  # noqa: SLF001
    startup = _run_startup_check()
    return {
        'local_scheduler': status,
        'legacy_windows_scheduler_tasks': legacy_tasks,
        'startup_registration': startup,
    }


def _has_residue(state: Dict[str, object]) -> bool:
    """Return true when host residues are still detected."""
    scheduler = state.get('local_scheduler', {}) if isinstance(state, dict) else {}
    legacy = state.get('legacy_windows_scheduler_tasks', {}) if isinstance(state, dict) else {}
    startup = state.get('startup_registration', {}) if isinstance(state, dict) else {}
    legacy_detected = bool(legacy.get('detected'))
    startup_registered = bool(startup.get('registered'))
    running = bool(scheduler.get('running'))
    orphan_count = int(scheduler.get('orphan_count') or 0)
    return bool(legacy_detected or startup_registered or running or orphan_count > 0)


def _run_manage_local_scheduler_action(action: str) -> Dict[str, object]:
    """Run manage_local_scheduler action."""
    defaults = dict(vars(manage_local_scheduler._DEFAULTS))  # noqa: SLF001
    args = SimpleNamespace(**defaults)
    args.action = action
    args.force = True
    code = int(manage_local_scheduler._run(args))  # noqa: SLF001
    return {'action': f'manage_local_scheduler:{action}', 'exit_code': code}


def _run_schedule_legacy_remove() -> Dict[str, object]:
    """Run schedule_autonomous_evolve --remove."""
    args = SimpleNamespace(
        apply=False,
        check=False,
        remove=True,
        task_prefix=schedule_autonomous_evolve.TASK_PREFIX_DEFAULT,
        daily_time=schedule_autonomous_evolve.DAILY_TIME_DEFAULT,
        weekly_day=schedule_autonomous_evolve.WEEKLY_DAY_DEFAULT,
        weekly_time=schedule_autonomous_evolve.WEEKLY_TIME_DEFAULT,
        include_poll=schedule_autonomous_evolve.INCLUDE_POLL_DEFAULT,
        poll_every_minutes=schedule_autonomous_evolve.POLL_EVERY_MINUTES_DEFAULT,
        poll_start_time=schedule_autonomous_evolve.POLL_START_TIME_DEFAULT,
        poll_profile=schedule_autonomous_evolve.POLL_PROFILE_DEFAULT,
        poll_commit_retries=schedule_autonomous_evolve.POLL_COMMIT_RETRIES_DEFAULT,
        poll_no_verify_fallback=schedule_autonomous_evolve.POLL_NO_VERIFY_FALLBACK_DEFAULT,
        poll_continue_on_failure=schedule_autonomous_evolve.POLL_CONTINUE_ON_FAILURE_DEFAULT,
        python_executable='',
        log_dir=str(schedule_autonomous_evolve.LOG_DIR_DEFAULT),
        wrapper_dir=str(schedule_autonomous_evolve.WRAPPER_DIR_DEFAULT),
        report_json=str(schedule_autonomous_evolve.REPORT_JSON_DEFAULT),
        allow_legacy_apply=False,
    )
    code = int(schedule_autonomous_evolve._run(args))  # noqa: SLF001
    return {'action': 'schedule_autonomous_evolve:remove', 'exit_code': code}


def _run_startup_check() -> Dict[str, object]:
    """Run startup registration check."""
    defaults = dict(vars(install_local_scheduler_startup._DEFAULTS))  # noqa: SLF001
    args = SimpleNamespace(**defaults)
    args.apply = False
    args.check = True
    args.remove = False
    code = int(install_local_scheduler_startup._run(args))  # noqa: SLF001
    report_path = _resolve_path(repo_root(), str(args.report_path))
    payload: Dict[str, object] = {
        'exit_code': code,
        'registered': False,
        'report_path': str(report_path),
    }
    if report_path.exists():
        try:
            content = json.loads(report_path.read_text(encoding='utf-8'))
        except ValueError:
            return payload
        records = content.get('records') if isinstance(content, dict) else None
        if isinstance(records, list) and records:
            payload['registered'] = bool(records[0].get('registered'))
            payload['records'] = records
    return payload


def _run_startup_remove() -> Dict[str, object]:
    """Remove startup registration."""
    defaults = dict(vars(install_local_scheduler_startup._DEFAULTS))  # noqa: SLF001
    args = SimpleNamespace(**defaults)
    args.apply = False
    args.check = False
    args.remove = True
    code = int(install_local_scheduler_startup._run(args))  # noqa: SLF001
    return {'action': 'install_local_scheduler_startup:remove', 'exit_code': code}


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
