"""Normalize var/ layout into canonical subdirectories."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.artifacts.policy import VAR_ARTIFACT_SUBDIRS
from di_effect_tooling.artifacts.policy import VAR_CANONICAL_DIRS
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


NONCANONICAL_DIR_MAP = {
    'airflow': 'tools/airflow',
    'airflow-artifacts': 'artifacts/e2e/airflow',
    'artifacts/evidence': 'evidence',
    'diagrams': 'artifacts/diagrams',
    'e2e-artifacts': 'artifacts/e2e',
    'e2e-artifacts-py312': 'artifacts/e2e/py312',
    'pip-wheels': 'cache/pip/wheels',
    'poetry-dev': 'venvs/poetry-dev',
    'state': 'evidence',
    'test-reports': 'reports/tests',
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Normalize var/ layout.', add_completion=False)

# Helpers


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(False, '--apply', help='Execute moves instead of dry-run.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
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

    _prepare_var_dirs(var_root, args.apply)
    _move_noncanonical_dirs(var_root, actions, args.apply)
    _move_root_files(var_root, actions, args.apply)
    _move_remaining(var_root, actions, args.apply)
    return _emit_actions(actions, args.apply)


# ============================================================================
# Helpers
# ============================================================================


def _unique_path(path: Path) -> Path:
    """Return unique path."""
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
    """Merge dir."""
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
    """Return move path."""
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
    """Build collect root entries."""
    if not var_root.exists():
        return []
    return list(var_root.iterdir())


def _prepare_var_dirs(var_root: Path, apply: bool) -> None:
    """Prepare var dirs."""
    if not apply:
        return
    for name in VAR_CANONICAL_DIRS:
        (var_root / name).mkdir(parents=True, exist_ok=True)
    artifacts_root = var_root / 'artifacts'
    for name in VAR_ARTIFACT_SUBDIRS:
        (artifacts_root / name).mkdir(parents=True, exist_ok=True)


def _move_noncanonical_dirs(var_root: Path, actions: List[str], apply: bool) -> None:
    """Return move non-canonical dirs."""
    for entry_name, dest in NONCANONICAL_DIR_MAP.items():
        src = var_root / entry_name
        dst = var_root / dest
        _move_path(src, dst, actions, apply)


def _move_root_files(var_root: Path, actions: List[str], apply: bool) -> None:
    """Return move root files."""
    docs_dir = var_root / 'artifacts' / 'docs'
    duckdb_dir = var_root / 'data' / 'duckdb'
    for entry in _collect_root_entries(var_root):
        name = entry.name
        if name in VAR_CANONICAL_DIRS or name in NONCANONICAL_DIR_MAP:
            continue
        if entry.is_file() and entry.suffix in ('.html', '.js'):
            _move_path(entry, docs_dir / entry.name, actions, apply)
            continue
        if entry.is_file() and entry.suffix == '.duckdb':
            _move_path(entry, duckdb_dir / entry.name, actions, apply)


def _move_remaining(var_root: Path, actions: List[str], apply: bool) -> None:
    """Return move remaining."""
    for entry in _collect_root_entries(var_root):
        name = entry.name
        if name in VAR_CANONICAL_DIRS:
            continue
        if name in NONCANONICAL_DIR_MAP:
            continue
        quarantine_target = var_root / 'tmp' / 'noncanonical' / name
        _move_path(entry, quarantine_target, actions, apply)


def _emit_actions(actions: List[str], apply: bool) -> int:
    """Emit actions."""
    if not actions:
        emit_line('No normalization needed.')
        return 0
    if not apply:
        emit_line('Planned moves (use --apply to execute):')
        for action in actions:
            emit_line(f'- {action}')
        return 0
    emit_line('Applied moves:')
    for action in actions:
        emit_line(f'- {action}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
