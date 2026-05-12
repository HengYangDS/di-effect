"""Data-map local runtime command.

Responsibility: orchestrate health overrides, snapshot generation, and the optional local API server.
Usage: invoke through `di-effect tools data-map` or import ``app`` for command-plane registration.
Boundary: CLI binding plus local runtime orchestration only; generation details live in sibling packages.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import os
import sys
from pathlib import Path
from typing import Dict
from typing import Optional

# isort: split
from di_effect_stdlib.config.defaults import resolve_default_bind_host
from di_effect_stdlib.config.defaults import resolve_default_port
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_int
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.env.files import load_env_file
from di_effect_tooling.repo.env.resolution import resolve_tools_env_file
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths

# ============================================================================
# Bootstrap
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_OUT_DIR = _REPO_ROOT / 'var' / 'tools' / 'data_map'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run data map snapshot generation locally.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    datasets: str = typer.Option(
        '', '--datasets', help='Comma list of dataset ids for health overrides.'
    ),
    health_template: str = typer.Option(
        '', '--health-template', help='Template or mapping JSON path.'
    ),
    health_out: str = typer.Option('', '--health-out', help='Health overrides output path.'),
    out_dir: str = typer.Option('', '--out-dir', help='Snapshot output directory.'),
    skip_overrides: bool = typer.Option(
        False, '--skip-overrides', help='Skip health overrides generation.'
    ),
    skip_snapshot: bool = typer.Option(False, '--skip-snapshot', help='Skip snapshot generation.'),
    serve: bool = typer.Option(False, '--serve', help='Start the data map API server.'),
    host: str = typer.Option('', '--host', help='Server host.'),
    port: int = typer.Option(0, '--port', help='Server port.'),
    reload: bool = typer.Option(False, '--reload', help='Enable uvicorn reload.'),
    data_map_path: str = typer.Option(
        '', '--data-map-path', help='Snapshot path for the API server.'
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run local data map snapshot generation."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_tools_env_defaults(root: Path) -> Dict[str, str]:
    env_path = resolve_tools_env_file(root)
    if env_path is None or not env_path.is_file():
        return {}
    try:
        return load_env_file(env_path)
    except Exception:  # noqa: BLE001 - local fallback only
        return {}


def _resolve_host(raw: str) -> str:
    if raw:
        return raw
    tools_env_defaults = _load_tools_env_defaults(_REPO_ROOT)
    return str(
        get_env(
            'DATA_MAP_HOST',
            default=str(tools_env_defaults.get('DATA_MAP_HOST') or resolve_default_bind_host()),
        )
    )


def _resolve_port(raw: int) -> int:
    if raw:
        return int(raw)
    tools_env_defaults = _load_tools_env_defaults(_REPO_ROOT)
    return get_env_int(
        'DATA_MAP_PORT',
        default=int(tools_env_defaults.get('DATA_MAP_PORT') or resolve_default_port(8000)),
    )


def _resolve_path(raw: Optional[str], default: Path) -> Path:
    if raw:
        path = Path(raw)
        if not path.is_absolute():
            path = _REPO_ROOT / path
        return path
    return default


def _run_overrides(args: RuntimeNamespace, out_dir: Path) -> Optional[Path]:
    import di_effect_tooling.tools.data_map.generation.health_overrides as health_overrides

    if args.skip_overrides:
        return None
    health_out = _resolve_path(args.health_out, out_dir / 'health_overrides.json')
    os.environ['DI_EFFECT_DATA_MAP_HEALTH_OUT'] = str(health_out)
    if args.datasets:
        os.environ['DI_EFFECT_DATA_MAP_HEALTH_DATASETS'] = args.datasets
    if args.health_template:
        os.environ['DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE'] = args.health_template
    exit_code = health_overrides.main()
    if exit_code != 0:
        raise RuntimeError('health overrides generation failed')
    return health_out


def _run_snapshot(out_dir: Path, health_path: Optional[Path]) -> Path:
    import di_effect_tooling.tools.data_map.generation.snapshot as snapshot

    os.environ['DI_EFFECT_DATA_MAP_OUT_DIR'] = str(out_dir)
    if health_path and health_path.exists():
        os.environ['DI_EFFECT_DATA_MAP_HEALTH_PATH'] = str(health_path)
    exit_code = snapshot.main()
    if exit_code != 0:
        raise RuntimeError('snapshot generation failed')
    return out_dir / 'data_map.json'


def _run_server(snapshot_path: Path, args: RuntimeNamespace) -> int:
    os.environ['DI_EFFECT_DATA_MAP_PATH'] = str(snapshot_path)
    if not snapshot_path.exists():
        emit_line(f'warning: snapshot not found at {snapshot_path}', file=sys.stderr)
    if importlib.util.find_spec('fastapi') is None:
        emit_line('fastapi is not installed; install it to run the server.', file=sys.stderr)
        return 1
    if importlib.util.find_spec('uvicorn') is None:
        emit_line('uvicorn is not installed; install it to run the server.', file=sys.stderr)
        return 1
    import uvicorn

    uvicorn.run(
        'di_effect_tooling.tools.data_map.service.app:app',
        host=_resolve_host(args.host),
        port=_resolve_port(args.port),
        reload=args.reload,
    )
    return 0


def _run(args: RuntimeNamespace) -> int:
    out_dir = _resolve_path(args.out_dir, _DEFAULT_OUT_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    health_path = None
    snapshot_path = out_dir / 'data_map.json'
    try:
        if not args.skip_overrides:
            health_path = _run_overrides(args, out_dir)
        if not args.skip_snapshot:
            snapshot_path = _run_snapshot(out_dir, health_path)
        if args.data_map_path:
            snapshot_path = _resolve_path(args.data_map_path, snapshot_path)
        if args.serve:
            return _run_server(snapshot_path, args)
    except RuntimeError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 1
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
