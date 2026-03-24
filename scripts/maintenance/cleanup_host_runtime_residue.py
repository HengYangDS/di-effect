"""Check and clean host runtime residues under Docker-first Temporal governance."""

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
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_HOST_RUNTIME_RESIDUE_CLEANUP_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from scripts.maintenance import manage_autonomy_service

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_CLEANUP_HOST_RUNTIME_RESIDUE_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/cleanup_host_runtime_residue.toml')
_PROFILE_PKGDATA_REL = (
    'pkgdata',
    'profiles',
    'automation',
    'cleanup_host_runtime_residue.toml',
)

_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)

_DEFAULTS = SimpleNamespace(
    apply=bool(_PROFILE['defaults']['apply']),
    strict=bool(_PROFILE['defaults']['strict']),
    max_heartbeat_age_seconds=int(_PROFILE['defaults']['max_heartbeat_age_seconds']),
    force=bool(_PROFILE['defaults']['force']),
    report_path=str(
        _PROFILE['defaults']['report_path'] or AUTONOMY_HOST_RUNTIME_RESIDUE_CLEANUP_JSON
    ),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check and optionally clean host runtime residues.',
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
    max_heartbeat_age_seconds: int = typer.Option(
        _DEFAULTS.max_heartbeat_age_seconds,
        '--max-heartbeat-age-seconds',
        min=1,
        help='Threshold used when evaluating stale local scheduler heartbeat residue.',
    ),
    force: bool = typer.Option(
        _DEFAULTS.force,
        '--force/--no-force',
        help='Force-terminate detected legacy local scheduler processes during apply.',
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
    """Run host runtime residue cleanup flow."""
    args = SimpleNamespace(
        apply=apply,
        strict=strict,
        max_heartbeat_age_seconds=max_heartbeat_age_seconds,
        force=force,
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

    before = _collect_state(max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds))
    actions: List[Dict[str, object]] = []
    if mode == 'apply':
        cleanup = manage_autonomy_service._run_reap_orphans(  # noqa: SLF001
            force=bool(args.force),
            max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds),
        )
        actions.append({'action': 'manage_autonomy_service:reap-orphans', **cleanup})

    after = _collect_state(max_heartbeat_age_seconds=int(args.max_heartbeat_age_seconds))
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
    output_path = resolve_repo_path(root, str(args.report_path))
    _write_json(output_path, payload)

    emit_line(
        'Host runtime residue cleanup mode={0} residue={1} report={2}'.format(
            mode,
            has_residue,
            output_path,
        )
    )

    if mode == 'apply':
        return 0 if not has_residue else 1
    return 1 if bool(args.strict) and has_residue else 0


def _collect_state(*, max_heartbeat_age_seconds: int) -> Dict[str, object]:
    """Collect host runtime residue state."""
    local_scheduler = manage_autonomy_service._scheduler_status(  # noqa: SLF001
        max_heartbeat_age_seconds=max_heartbeat_age_seconds
    )
    windows_scheduler_tasks = manage_autonomy_service._inspect_windows_scheduler_tasks()  # noqa: SLF001
    return {
        'local_scheduler': local_scheduler,
        'windows_scheduler_tasks': windows_scheduler_tasks,
    }


def _has_residue(state: Dict[str, object]) -> bool:
    """Return true when host residues are still detected."""
    scheduler = state.get('local_scheduler', {}) if isinstance(state, dict) else {}
    windows_tasks = state.get('windows_scheduler_tasks', {}) if isinstance(state, dict) else {}

    running = bool(scheduler.get('running'))
    orphan_count = int(scheduler.get('orphan_count') or 0)
    legacy_files = list(scheduler.get('legacy_files_present') or [])
    startup_files = list(scheduler.get('startup_files_present') or [])

    windows_query_failed = (
        bool(windows_tasks.get('supported')) and int(windows_tasks.get('query_exit_code', 0)) != 0
    )
    windows_detected = bool(list(windows_tasks.get('detected') or []))

    return bool(
        running
        or orphan_count > 0
        or legacy_files
        or startup_files
        or windows_detected
        or windows_query_failed
    )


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
