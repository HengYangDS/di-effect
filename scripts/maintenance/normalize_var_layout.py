"""Normalize var/ layout into canonical subdirectories."""

import argparse
import shutil
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import repo_root


CANONICAL_DIRS = (
    'artifacts',
    'benchmarks',
    'cache',
    'data',
    'evidence',
    'reports',
    'tools',
    'venvs',
    'tmp',
)
ARTIFACT_SUBDIRS = (
    'docs',
    'e2e',
)

LEGACY_DIR_MAP = {
    'airflow': 'tools/airflow',
    'airflow-artifacts': 'artifacts/e2e/airflow',
    'artifacts/evidence': 'evidence',
    'reports/benchmarks': 'benchmarks',
    'e2e-artifacts': 'artifacts/e2e',
    'e2e-artifacts-py312': 'artifacts/e2e/py312',
    'pip-wheels': 'cache/pip/wheels',
    'poetry-dev': 'venvs/poetry-dev',
    'test-reports': 'reports/tests',
}


def _unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    for idx in range(1, 1000):
        candidate = path.with_name(f'{stem}_{idx}{suffix}')
        if not candidate.exists():
            return candidate
    return path


def _merge_dir(src: Path, dst: Path, actions: List[str], apply: bool) -> None:
    if not apply:
        actions.append(f'MOVE {src} -> {dst} (merge)')
        return
    dst.mkdir(parents=True, exist_ok=True)
    for entry in src.iterdir():
        target = dst / entry.name
        if entry.is_dir() and target.exists():
            _merge_dir(entry, target, actions, apply=True)
        else:
            target = _unique_path(target)
            try:
                shutil.move(str(entry), str(target))
                actions.append(f'MOVE {entry} -> {target}')
            except OSError as exc:
                actions.append(f'SKIP {entry} -> {target} ({exc})')
    try:
        src.rmdir()
    except OSError:
        return


def _move_path(src: Path, dst: Path, actions: List[str], apply: bool) -> None:
    if not src.exists():
        return
    if src.is_dir():
        if dst.exists():
            _merge_dir(src, dst, actions, apply)
            return
        if not apply:
            actions.append(f'MOVE {src} -> {dst}')
            return
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        actions.append(f'MOVE {src} -> {dst}')
        return
    target = _unique_path(dst)
    if not apply:
        actions.append(f'MOVE {src} -> {target}')
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.move(str(src), str(target))
        actions.append(f'MOVE {src} -> {target}')
    except OSError as exc:
        actions.append(f'SKIP {src} -> {target} ({exc})')


def _collect_root_entries(var_root: Path) -> List[Path]:
    if not var_root.exists():
        return []
    return [entry for entry in var_root.iterdir()]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Normalize var/ layout.')
    parser.add_argument('--apply', action='store_true')
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = repo_root()
    var_root = root / 'var'
    actions: List[str] = []

    if args.apply:
        for name in CANONICAL_DIRS:
            (var_root / name).mkdir(parents=True, exist_ok=True)
        artifacts_root = var_root / 'artifacts'
        for name in ARTIFACT_SUBDIRS:
            (artifacts_root / name).mkdir(parents=True, exist_ok=True)

    for legacy, dest in LEGACY_DIR_MAP.items():
        src = var_root / legacy
        dst = var_root / dest
        _move_path(src, dst, actions, args.apply)

    docs_dir = var_root / 'artifacts' / 'docs'
    duckdb_dir = var_root / 'data' / 'duckdb'

    for entry in _collect_root_entries(var_root):
        name = entry.name
        if name in CANONICAL_DIRS:
            continue
        if name in LEGACY_DIR_MAP:
            continue
        if entry.is_file() and entry.suffix in ('.html', '.js'):
            _move_path(entry, docs_dir / entry.name, actions, args.apply)
            continue
        if entry.is_file() and entry.suffix == '.duckdb':
            _move_path(entry, duckdb_dir / entry.name, actions, args.apply)
            continue

    for entry in _collect_root_entries(var_root):
        name = entry.name
        if name in CANONICAL_DIRS:
            continue
        if name in LEGACY_DIR_MAP:
            continue
        legacy_target = var_root / 'tmp' / 'legacy' / name
        _move_path(entry, legacy_target, actions, args.apply)

    if not actions:
        print('No normalization needed.')
        return 0

    if not args.apply:
        print('Planned moves (use --apply to execute):')
        for action in actions:
            print(f'- {action}')
        return 0

    print('Applied moves:')
    for action in actions:
        print(f'- {action}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
