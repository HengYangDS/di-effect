"""Cross-platform runner for local data map snapshots."""

import argparse
import importlib.util
import os
import sys
from pathlib import Path
from typing import Optional


REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT_DIR = REPO_ROOT / 'var' / 'tools' / 'data_map'


def _bootstrap_pythonpath() -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    packages_dir = REPO_ROOT / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


_bootstrap_pythonpath()

from tools.data_map.scripts import generate_health_overrides  # noqa: E402
from tools.data_map.scripts import generate_snapshot  # noqa: E402


def _resolve_path(raw: Optional[str], default: Path) -> Path:
    if raw:
        path = Path(raw)
        if not path.is_absolute():
            path = REPO_ROOT / path
        return path
    return default


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Run data map snapshot generation locally.')
    parser.add_argument('--datasets', default='', help='Comma list of dataset ids for health overrides.')
    parser.add_argument('--health-template', default='', help='Template or mapping JSON path.')
    parser.add_argument('--health-out', default='', help='Health overrides output path.')
    parser.add_argument('--out-dir', default='', help='Snapshot output directory.')
    parser.add_argument('--skip-overrides', action='store_true', help='Skip health overrides generation.')
    parser.add_argument('--skip-snapshot', action='store_true', help='Skip snapshot generation.')
    parser.add_argument('--serve', action='store_true', help='Start the data map API server.')
    parser.add_argument('--host', default='127.0.0.1', help='Server host.')
    parser.add_argument('--port', type=int, default=8000, help='Server port.')
    parser.add_argument('--reload', action='store_true', help='Enable uvicorn reload.')
    parser.add_argument('--data-map-path', default='', help='Snapshot path for the API server.')
    return parser


def _run_overrides(args, out_dir: Path) -> Optional[Path]:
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
    os.environ['DI_EFFECT_DATA_MAP_OUT_DIR'] = str(out_dir)
    if health_path and health_path.exists():
        os.environ['DI_EFFECT_DATA_MAP_HEALTH_PATH'] = str(health_path)
    exit_code = generate_snapshot.main()
    if exit_code != 0:
        raise RuntimeError('snapshot generation failed')
    return out_dir / 'data_map.json'


def _run_server(snapshot_path: Path, args) -> int:
    os.environ['DI_EFFECT_DATA_MAP_PATH'] = str(snapshot_path)
    if not snapshot_path.exists():
        print(f'warning: snapshot not found at {snapshot_path}', file=sys.stderr)
    if importlib.util.find_spec('uvicorn') is None:
        print('uvicorn is not installed; install it to run the server.', file=sys.stderr)
        return 1
    import uvicorn

    uvicorn.run(
        'tools.data_map.app:app',
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
    return 0


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()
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
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
