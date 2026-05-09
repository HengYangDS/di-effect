"""Workspace IDE settings control."""

# ============================================================================
# Imports
# ============================================================================

import filecmp
import shutil
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_TEMPLATE_DIR = Path('.config/ide/pycharm')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync tracked IDE settings.', add_completion=False)


@app.command('apply')
def apply_command(
    ctx: typer.Context,
    ide_dir: str = typer.Option('.idea', '--ide-dir', help='IDE settings directory to update.'),
    check: bool = check_option(help_text='Check without writing changes.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Apply tracked PyCharm settings to one IDE directory."""
    return run_local_prepared_command(locals(), runner=_run_sync)


@app.command('sync')
def sync_command(
    ctx: typer.Context,
    ide_dir: str = typer.Option('.config/ide/pycharm', '--ide-dir', help='IDE settings directory.'),
    check: bool = check_option(help_text='Check without writing changes.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync or validate tracked PyCharm settings."""
    return run_local_prepared_command(locals(), runner=_run_sync)


# ============================================================================
# Public API
# ============================================================================


def sync_ide_settings(
    *,
    check: bool = False,
    ide_dir: str = '.idea',
    root: Optional[Path] = None,
) -> int:
    """Sync or validate tracked PyCharm settings for one target directory."""
    root_path = (root or repo_root()).resolve()
    return _sync_template(root_path, ide_dir=str(ide_dir or ''), check=check)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_sync(args: object) -> int:
    return sync_ide_settings(
        check=namespace_bool(args, 'check'),
        ide_dir=namespace_str(args, 'ide_dir'),
    )


def _sync_template(root: Path, *, ide_dir: str, check: bool) -> int:
    source = root / _TEMPLATE_DIR
    target = (root / ide_dir).resolve()
    if not source.is_dir():
        emit_line(f'Missing IDE template: {_TEMPLATE_DIR.as_posix()}')
        return 1
    if source.resolve() == target:
        emit_line(f'IDE settings current: {target.relative_to(root).as_posix()}')
        return 0
    drift = _collect_drift(source, target)
    if check:
        if drift:
            for item in drift:
                emit_line(item)
            return 1
        emit_line(f'IDE settings current: {target.relative_to(root).as_posix()}')
        return 0
    _copy_tree(source, target)
    emit_line(f'IDE settings synced: {target.relative_to(root).as_posix()}')
    return 0


def _collect_drift(source: Path, target: Path) -> List[str]:
    drift: List[str] = []
    for source_path in sorted(path for path in source.rglob('*') if path.is_file()):
        rel = source_path.relative_to(source)
        target_path = target / rel
        if not target_path.is_file():
            drift.append(f'missing:{target_path.as_posix()}')
            continue
        if not filecmp.cmp(source_path, target_path, shallow=False):
            drift.append(f'changed:{target_path.as_posix()}')
    return drift


def _copy_tree(source: Path, target: Path) -> None:
    for source_path in sorted(path for path in source.rglob('*') if path.is_file()):
        rel = source_path.relative_to(source)
        target_path = target / rel
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target_path)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
