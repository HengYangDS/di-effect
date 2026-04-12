"""Cross-platform runner for local data map snapshots."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util  # noqa: I001 - keep section spacing aligned with module layout rules
import os
import sys
from pathlib import Path
from typing import Dict
from typing import Optional

# ============================================================================
# Local Imports
# ============================================================================

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_repo_paths
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.env import resolve_tools_env_file
from di_effect_stdlib.config.defaults import resolve_default_bind_host
from di_effect_stdlib.config.defaults import resolve_default_port
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_int

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = bootstrap_repo_paths(Path(__file__))
DEFAULT_OUT_DIR = REPO_ROOT / 'var' / 'tools' / 'data_map'
TOOLS_ENV_DEFAULTS = {}


def _load_tools_env_defaults(root: Path) -> Dict[str, str]:
    """Load tools env defaults from the canonical local/example env file."""
    env_path = resolve_tools_env_file(root)
    if env_path is None or not env_path.is_file():
        return {}
    try:
        return load_env_file(env_path)
    except Exception:  # noqa: BLE001 - local fallback only
        return {}


TOOLS_ENV_DEFAULTS = _load_tools_env_defaults(REPO_ROOT)
DEFAULT_HOST = get_env(
    'DATA_MAP_HOST',
    default=str(TOOLS_ENV_DEFAULTS.get('DATA_MAP_HOST') or resolve_default_bind_host()),
)
DEFAULT_PORT = get_env_int(
    'DATA_MAP_PORT',
    default=int(TOOLS_ENV_DEFAULTS.get('DATA_MAP_PORT') or resolve_default_port(8000)),
)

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
    host: str = typer.Option(DEFAULT_HOST, '--host', help='Server host.'),
    port: int = typer.Option(DEFAULT_PORT, '--port', help='Server port.'),
    reload: bool = typer.Option(False, '--reload', help='Enable uvicorn reload.'),
    data_map_path: str = typer.Option(
        '', '--data-map-path', help='Snapshot path for the API server.'
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run local data map snapshot generation."""
    args = prepare_cli_args(
        ctx,
        datasets=datasets,
        health_template=health_template,
        health_out=health_out,
        out_dir=out_dir,
        skip_overrides=skip_overrides,
        skip_snapshot=skip_snapshot,
        serve=serve,
        host=host,
        port=port,
        reload=reload,
        data_map_path=data_map_path,
<<<<<<< HEAD
||||||| cdf0a5b61
    )
    apply_cli_options(
        ctx,
        args,
=======
    )
    prepare_cli_args(
        ctx,
>>>>>>> dev
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        **vars(args),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_path(raw: Optional[str], default: Path) -> Path:
    """Resolve path."""
    if raw:
        path = Path(raw)
        if not path.is_absolute():
            path = REPO_ROOT / path
        return path
    return default


def _run_overrides(args, out_dir: Path) -> Optional[Path]:
    """Run overrides."""
    from tools.data_map.scripts import generate_health_overrides

    if args.skip_overrides:
        return None
    health_out = _resolve_path(args.health_out, out_dir / 'health_overrides.json')
    os.environ['DI_EFFECT_DATA_MAP_HEALTH_OUT'] = str(health_out)
    if args.datasets:
        os.environ['DI_EFFECT_DATA_MAP_HEALTH_DATASETS'] = args.datasets
    if args.health_template:
        os.environ['DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE'] = args.health_template
    exit_code = generate_health_overrides.main()
    if exit_code != 0:
        raise RuntimeError('health overrides generation failed')
    return health_out


def _run_snapshot(out_dir: Path, health_path: Optional[Path]) -> Path:
    """Run snapshot."""
    from tools.data_map.scripts import generate_snapshot

    os.environ['DI_EFFECT_DATA_MAP_OUT_DIR'] = str(out_dir)
    if health_path and health_path.exists():
        os.environ['DI_EFFECT_DATA_MAP_HEALTH_PATH'] = str(health_path)
    exit_code = generate_snapshot.main()
    if exit_code != 0:
        raise RuntimeError('snapshot generation failed')
    return out_dir / 'data_map.json'


def _run_server(snapshot_path: Path, args) -> int:
    """Run server."""
    os.environ['DI_EFFECT_DATA_MAP_PATH'] = str(snapshot_path)
    if not snapshot_path.exists():
        emit_line(f'warning: snapshot not found at {snapshot_path}', file=sys.stderr)
    if importlib.util.find_spec('uvicorn') is None:
        emit_line('uvicorn is not installed; install it to run the server.', file=sys.stderr)
        return 1
    import uvicorn

    uvicorn.run(
        'tools.data_map.app:app',
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
    return 0


def _run(args) -> int:
    """Run."""
    out_dir = _resolve_path(args.out_dir, DEFAULT_OUT_DIR)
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


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
