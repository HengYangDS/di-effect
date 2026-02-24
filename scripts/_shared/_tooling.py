"""Tooling helpers for CLI scripts."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from typing import Optional
from typing import Sequence

from di_effect_cli.output import emit_line
from scripts._shared._script_utils import format_path

# ============================================================================
# Public API
# ============================================================================


def resolve_config_path(
    path: Path,
    *,
    root: Path,
    label: str = 'Config',
) -> Optional[Path]:
    config_file = Path(path).resolve()
    if config_file.exists():
        return config_file
    emit_line(f'{label} not found: {format_path(config_file, root)}')
    return None


def require_executable(name: str, *, install_hint: str) -> Optional[str]:
    exe = shutil.which(name)
    if exe:
        return exe
    emit_line(f'{name} is not available. {install_hint}')
    return None


def find_executable(name: str) -> Optional[str]:
    return shutil.which(name)


def resolve_npx_command(
    package: str,
    *,
    exec_name: Optional[str] = None,
    install_hint: str,
) -> Sequence[str]:
    if exec_name:
        exe = shutil.which(exec_name)
        if exe:
            return [exe]
    npx = shutil.which('npx')
    if npx:
        return [npx, '--yes', package]
    emit_line(f'{package} is not available. {install_hint}')
    raise SystemExit(1)
