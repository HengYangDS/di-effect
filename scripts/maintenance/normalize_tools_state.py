"""Normalize tool state and legacy tool backups into var/tools."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_tooling.artifacts.policy import TOOLS_STATE_PATTERNS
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
LEGACY_TOOLS_BACKUP_ROOT = Path('var') / 'backups' / 'tools-state'
CANONICAL_TOOLS_BACKUP_ROOT = Path('var') / 'tools' / 'backups' / 'tools-state'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Normalize tools/ state and legacy tool backups into var/tools.',
    add_completion=False,
)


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
    tools_root = root / 'tools'
    var_tools_root = root / 'var' / 'tools'
    actions: List[str] = []

    if tools_root.exists():
        targets = sorted(iter_paths_by_root_glob(root, TOOLS_STATE_PATTERNS))
        for src in targets:
            try:
                rel = src.relative_to(tools_root)
            except ValueError:
                continue
            dst = var_tools_root / rel
            _move_path(src, dst, actions, args.apply)
    _normalize_legacy_tool_backups(root, actions, apply=args.apply)

    if not actions:
        emit_line('No normalization needed.')
        return 0

    if not args.apply:
        emit_line('Planned moves (use --apply to execute):')
        for action in actions:
            emit_line(f'- {action}')
        return 0

    emit_line('Applied moves:')
    for action in actions:
        emit_line(f'- {action}')
    return 0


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


def _normalize_legacy_tool_backups(root: Path, actions: List[str], *, apply: bool) -> None:
    """Move legacy tool backup snapshots under var/tools/backups."""
    legacy_root = root / LEGACY_TOOLS_BACKUP_ROOT
    if not legacy_root.exists():
        return
    canonical_root = root / CANONICAL_TOOLS_BACKUP_ROOT
    _move_path(legacy_root, canonical_root, actions, apply)
    _prune_empty_dirs(
        legacy_root.parent,
        stop_at=root / 'var',
        actions=actions,
        apply=apply,
    )


def _prune_empty_dirs(
    path: Path,
    *,
    stop_at: Path,
    actions: List[str],
    apply: bool,
) -> None:
    """Remove empty legacy directories after normalization."""
    current = path
    while current.exists() and current != stop_at:
        try:
            is_empty = not any(current.iterdir())
        except OSError:
            return
        if not is_empty:
            return
        if not apply:
            actions.append(f'RMDIR {current}')
            return
        current.rmdir()
        actions.append(f'RMDIR {current}')
        current = current.parent


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
