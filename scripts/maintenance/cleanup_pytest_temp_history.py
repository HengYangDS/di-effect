"""Clean stale pytest temp run directories under var/tmp/pytest."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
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

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_TARGET = Path('var') / 'tmp' / 'pytest'
RUN_PREFIX = 'run-'
DEFAULT_STALE_AFTER_SECONDS = 12 * 60 * 60

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Clean stale pytest temp run directories.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    apply: bool = typer.Option(
        False, '--apply', help='Remove stale directories instead of dry-run.'
    ),
    target: str = typer.Option(
        str(DEFAULT_TARGET), '--target', help='Pytest temp root to inspect.'
    ),
    stale_after_seconds: int = typer.Option(
        DEFAULT_STALE_AFTER_SECONDS,
        '--stale-after-seconds',
        min=0,
        help='Minimum directory age before cleanup.',
    ),
) -> int:
    """Run pytest temp cleanup."""
    args = SimpleNamespace(
        apply=apply,
        target=target,
        stale_after_seconds=stale_after_seconds,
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
    """Execute cleanup flow."""
    root = repo_root()
    target = _resolve_target(root, str(args.target))
    stale_dirs = _collect_stale_run_dirs(
        target,
        stale_after_seconds=int(args.stale_after_seconds),
    )
    if not stale_dirs:
        emit_line('No stale pytest run directories detected.')
        return 0

    emit_line('Stale pytest run directories detected:')
    for path in stale_dirs:
        emit_line(f'- {_display_path(root, path)}')

    if not bool(args.apply):
        emit_line('Dry-run mode enabled; no directories removed.')
        return 0

    failures: List[Path] = []
    for path in stale_dirs:
        if _remove_run_dir(path):
            emit_line(f'Removed {_display_path(root, path)}')
            continue
        failures.append(path)
        emit_line(f'Failed to remove {_display_path(root, path)}')

    return 1 if failures else 0


def _resolve_target(root: Path, target: str) -> Path:
    """Resolve target path relative to the repository root."""
    path = Path(target)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _collect_stale_run_dirs(
    target: Path,
    *,
    stale_after_seconds: int,
    now: Optional[float] = None,
) -> List[Path]:
    """Collect stale pytest run directories under target."""
    if not target.exists() or not target.is_dir():
        return []

    cutoff = (time.time() if now is None else now) - stale_after_seconds
    stale: List[Path] = []
    for path in _iter_run_dirs(target):
        try:
            is_stale = path.stat().st_mtime <= cutoff
        except OSError:
            is_stale = True
        if is_stale:
            stale.append(path)
    return stale


def _iter_run_dirs(target: Path) -> Iterable[Path]:
    """Yield pytest run directories from target."""
    try:
        candidates = list(target.iterdir())
    except OSError:
        return []
    return [
        path
        for path in sorted(candidates, key=lambda item: item.name)
        if path.is_dir() and path.name.startswith(RUN_PREFIX)
    ]


def _remove_run_dir(path: Path) -> bool:
    """Best-effort remove a run directory and report success."""
    shutil.rmtree(str(path), ignore_errors=True)
    try:
        return not path.exists()
    except OSError:
        return False


def _display_path(root: Path, path: Path) -> str:
    """Render a path relative to the repository root when possible."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
