"""Process execution helpers for tooling.

Responsibility: Provide subprocess and executable resolution helpers.
Usage: Call run_command/require_executable in CLI tooling scripts.
Boundary: Executes local commands only; no network access.
"""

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

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.paths.formatting import format_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_module_command',
    'find_executable',
    'require_executable',
    'resolve_config_path',
    'resolve_npx_command',
    'run_command',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_config_path(
    path: Path,
    *,
    root: Path,
    label: str = 'Config',
) -> Optional[Path]:
    """Resolve a config file path and report when missing.

    Args:
        path (Path): Config file path to resolve.
        root (Path): Repository root for display formatting.
        label (str): Label used in missing-file output.

    Returns:
        Optional[Path]: Resolved config path when present.
    """
    config_file = Path(path).resolve()
    if config_file.exists():
        return config_file
    emit_line(f'{label} not found: {format_path(config_file, root)}')
    return None


def require_executable(name: str, *, install_hint: str) -> Optional[str]:
    """Return the executable path or emit an install hint.

    Args:
        name (str): Executable name.
        install_hint (str): Installation hint to display when missing.

    Returns:
        Optional[str]: Executable path when found.
    """
    exe = shutil.which(name)
    if exe:
        return exe
    emit_line(f'{name} is not available. {install_hint}')
    return None


def find_executable(name: str) -> Optional[str]:
    """Return the executable path or None when missing.

    Args:
        name (str): Executable name.

    Returns:
        Optional[str]: Executable path when found.
    """
    return shutil.which(name)


def resolve_npx_command(
    package: str,
    *,
    exec_name: Optional[str] = None,
    install_hint: str,
) -> Sequence[str]:
    """Resolve an npx command for a package.

    Args:
        package (str): Package to execute.
        exec_name (Optional[str]): Explicit executable name.
        install_hint (str): Installation hint to display when missing.

    Returns:
        Sequence[str]: Command argv for subprocess execution.

    Raises:
        SystemExit: When npx is unavailable.
    """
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
    """Build a python -m invocation for a module.

    Args:
        module (str): Module name to execute.
        *args (str): Extra arguments for the module.

    Returns:
        list: Command argv for subprocess execution.
    """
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
    input_text: Optional[str] = None,
) -> subprocess.CompletedProcess:
    """Run a subprocess command and return the completed process.

    Args:
        command (Sequence[str]): Command argv to execute.
        cwd (Optional[Path]): Working directory.
        env (Optional[Dict[str, str]]): Environment override.
        stdin (Optional[Any]): stdin override.
        stdout (Optional[Any]): stdout override.
        stderr (Optional[Any]): stderr override.
        check (bool): Whether to raise on non-zero exit.
        capture_output (bool): Whether to capture stdout/stderr.
        timeout (Optional[float]): Timeout in seconds.
        text (bool): Use text mode for streams.
        encoding (Optional[str]): Encoding override when text mode.
        errors (Optional[str]): Error handler override.
        input_text (Optional[str]): Input payload for stdin.

    Returns:
        subprocess.CompletedProcess: Completed process result.

    Raises:
        ValueError: When incompatible stream options are supplied.
    """
    if capture_output and (stdout is not None or stderr is not None):
        raise ValueError('capture_output cannot be used with stdout/stderr')
    if input_text is not None and stdin is not None:
        raise ValueError('input_text cannot be used with stdin')
    if not text and (encoding is not None or errors is not None):
        raise ValueError('encoding/errors require text=True')
    cwd_value = str(cwd) if cwd is not None else None
    return subprocess.run(  # noqa: S603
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
        input=input_text,
        stdout=stdout,
        stderr=stderr,
    )
