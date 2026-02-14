"""Normalize var/ layout into canonical subdirectories."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

# ============================================================================
# Bootstrap
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Local Imports
# ============================================================================

from scripts._shared._artifact_policy import VAR_ARTIFACT_SUBDIRS  # noqa: E402
from scripts._shared._artifact_policy import VAR_CANONICAL_DIRS  # noqa: E402
from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

# ============================================================================
# Constants
# ============================================================================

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

# ============================================================================
# Helpers
# ============================================================================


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
    return list(var_root.iterdir())


# ============================================================================
# CLI
# ============================================================================


app = typer.Typer(help='Normalize var/ layout.', add_completion=False)


@app.command()
def run(  # noqa: C901, PLR0912
    ctx: typer.Context,
    apply: bool = typer.Option(False, '--apply', help='Execute moves instead of dry-run.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(apply=apply)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    var_root = root / 'var'
    actions: List[str] = []

    if args.apply:
        for name in VAR_CANONICAL_DIRS:
            (var_root / name).mkdir(parents=True, exist_ok=True)
        artifacts_root = var_root / 'artifacts'
        for name in VAR_ARTIFACT_SUBDIRS:
            (artifacts_root / name).mkdir(parents=True, exist_ok=True)

    for legacy, dest in LEGACY_DIR_MAP.items():
        src = var_root / legacy
        dst = var_root / dest
        _move_path(src, dst, actions, args.apply)

    docs_dir = var_root / 'artifacts' / 'docs'
    duckdb_dir = var_root / 'data' / 'duckdb'

    for entry in _collect_root_entries(var_root):
        name = entry.name
        if name in VAR_CANONICAL_DIRS:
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
        if name in VAR_CANONICAL_DIRS:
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
