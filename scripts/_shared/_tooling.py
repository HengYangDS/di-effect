"""Tooling helpers for CLI scripts."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any
from typing import Dict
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


def build_module_command(module: str, *args: str) -> list:
    return [sys.executable, '-m', module, *args]


def run_command(  # noqa: PLR0913
    command: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    stdin: Optional[Any] = None,
    stdout: Optional[Any] = None,
    stderr: Optional[Any] = None,
    check: bool = False,
    capture_output: bool = False,
    timeout: Optional[float] = None,
    text: bool = True,
    encoding: Optional[str] = None,
    errors: Optional[str] = None,
    input: Optional[str] = None,
) -> subprocess.CompletedProcess:
    if capture_output and (stdout is not None or stderr is not None):
        raise ValueError('capture_output cannot be used with stdout/stderr')
    if input is not None and stdin is not None:
        raise ValueError('input cannot be used with stdin')
    if not text and (encoding is not None or errors is not None):
        raise ValueError('encoding/errors require text=True')
    cwd_value = str(cwd) if cwd is not None else None
    return subprocess.run(
        list(command),
        cwd=cwd_value,
        env=env,
        check=check,
        capture_output=capture_output,
        text=text,
        timeout=timeout,
        encoding=encoding,
        errors=errors,
        stdin=stdin,
        input=input,
        stdout=stdout,
        stderr=stderr,
    )
