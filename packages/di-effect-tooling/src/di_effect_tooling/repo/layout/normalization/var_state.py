"""Var-layout normalization CLI.

Responsibility: move non-canonical ``var/`` runtime state into canonical quarantine locations.
Usage: invoke via ``di-effect repo normalize layout-state-var``.
Boundary: filesystem normalization only; layout validation stays in the var-layout policy check.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.artifacts.policy import VAR_POLICY
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.layout.dirnames import TOOLS_STATE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_NONCANONICAL_ROOT = Path('tmp') / 'noncanonical'
_VENV_ALIAS_TARGET = Path('venvs') / 'default'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Normalize non-canonical var/ layout state.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(False, '--apply', help='Move non-canonical state.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Normalize non-canonical ``var/`` layout state."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object) -> int:
    root = repo_root()
    var_root = root / VAR_DIRNAME
    if not var_root.exists():
        emit_line('No var/ directory found.')
        return 0
    actions: List[str] = []
    apply_changes = bool(getattr(args, 'apply', False))
    _normalize_venv_alias(var_root, actions, apply=apply_changes)
    _normalize_tools_root(var_root, actions, apply=apply_changes)
    _normalize_var_root(var_root, actions, apply=apply_changes)
    if not actions:
        emit_line('No var layout normalization needed.')
        return 0
    emit_line(
        'Normalized var layout state:' if apply_changes else 'Var layout normalization needed:'
    )
    for action in actions:
        emit_line(f'- {action}')
    return 0 if apply_changes else 1


def _normalize_venv_alias(var_root: Path, actions: List[str], *, apply: bool) -> None:
    source = var_root / 'venv'
    if not source.exists():
        return
    _move_or_record(
        source,
        _unique_destination(var_root / _VENV_ALIAS_TARGET),
        actions,
        apply=apply,
    )


def _normalize_tools_root(var_root: Path, actions: List[str], *, apply: bool) -> None:
    tools_root = var_root / TOOLS_STATE_DIRNAME
    if not tools_root.is_dir():
        return
    registered = frozenset(VAR_POLICY.tools_subdirs)
    for entry in sorted(tools_root.iterdir()):
        if entry.is_dir() and entry.name in registered:
            continue
        destination = _unique_destination(var_root / _NONCANONICAL_ROOT / 'tools_root' / entry.name)
        _move_or_record(entry, destination, actions, apply=apply)


def _normalize_var_root(var_root: Path, actions: List[str], *, apply: bool) -> None:
    canonical = frozenset(VAR_POLICY.canonical_dirs)
    for entry in sorted(var_root.iterdir()):
        if entry.name in canonical:
            continue
        destination = _unique_destination(var_root / _NONCANONICAL_ROOT / 'root' / entry.name)
        _move_or_record(entry, destination, actions, apply=apply)


def _move_or_record(source: Path, destination: Path, actions: List[str], *, apply: bool) -> None:
    actions.append(f'MOVE {source} -> {destination}')
    if not apply:
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(destination))


def _unique_destination(destination: Path) -> Path:
    if not destination.exists():
        return destination
    index = 1
    while True:
        candidate = destination.with_name(f'{destination.name}.{index}')
        if not candidate.exists():
            return candidate
        index += 1


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
