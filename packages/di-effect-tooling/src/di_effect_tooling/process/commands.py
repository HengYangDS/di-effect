"""Process execution helpers for tooling.

Responsibility: Run subprocess commands and resolve external executables.
Usage: Import in script runners and CLI tooling modules.
Boundary: Executes local commands only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.repo.paths.formatting import format_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'EXTERNAL_TEXT_ERRORS',
    'build_module_command',
    'decode_external_text',
    'find_executable',
    'resolve_openspec_command',
    'resolve_local_openspec_command',
    'resolve_windows_powershell_host',
    'require_executable',
    'resolve_config_path',
    'resolve_npx_command',
    'run_command',
    'run_timed_command',
    'TimedCommandResult',
]

# ============================================================================
# Public API
# ============================================================================

EXTERNAL_TEXT_ERRORS = 'replace'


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
    _emit_process_issue_report(
        '{0} Not Found'.format(label),
        rows=[('Path', format_path(config_file, root))],
    )
    return None


def require_executable(name: str, *, install_hint: str) -> Optional[str]:
    """Return the executable path or emit an install hint.

    Args:
        name (str): Executable name.
        install_hint (str): Installation hint to display when missing.

    Returns:
        Optional[str]: Executable path when found.
    """
    exe = find_executable(name)
    if exe:
        return exe
    _emit_process_issue_report(
        'Executable Not Available',
        rows=[('Name', name)],
        hint=install_hint,
    )
    return None


def find_executable(name: str) -> Optional[str]:
    """Return the executable path or None when missing.

    Args:
        name (str): Executable name.

    Returns:
        Optional[str]: Executable path when found.
    """
    resolved = shutil.which(name)
    if resolved:
        return resolved
    return _find_interpreter_sibling_executable(name)


def resolve_windows_powershell_host(*, required: bool = True) -> Optional[str]:
    """Return the preferred PowerShell host available on PATH.

    Args:
        required (bool): When True, raise when no PowerShell host is available.

    Returns:
        Optional[str]: Resolved PowerShell executable path.

    Raises:
        RuntimeError: When `required` is True and no host is available.
    """
    for candidate in ('pwsh', 'powershell', 'powershell.exe'):
        resolved = find_executable(candidate)
        if resolved:
            return resolved
    if required:
        raise RuntimeError(
            'No PowerShell host found on PATH; install PowerShell or add pwsh/powershell to PATH.'
        )
    return None


def resolve_local_openspec_command(*, strict_powershell_host: bool = False) -> Optional[List[str]]:
    """Resolve the local OpenSpec CLI command for the current host.

    Args:
        strict_powershell_host (bool): Raise when `openspec.ps1` exists but no
            PowerShell host is available on PATH.

    Returns:
        Optional[List[str]]: Resolved local command argv when available.

    Raises:
        RuntimeError: When `strict_powershell_host` is True and only
            `openspec.ps1` is present without a runnable PowerShell host.
    """
    for candidate in ('openspec.cmd', 'openspec.exe', 'openspec'):
        resolved = find_executable(candidate)
        if resolved:
            return [resolved]
    resolved_ps1 = find_executable('openspec.ps1')
    if not resolved_ps1:
        return None
    powershell = resolve_windows_powershell_host(required=False)
    if powershell:
        return [powershell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', resolved_ps1]
    if strict_powershell_host:
        raise RuntimeError(
            'Found openspec.ps1 but no PowerShell host is available on PATH. '
            'Install PowerShell or add pwsh/powershell to PATH.'
        )
    return None


def resolve_openspec_command(*, strict_powershell_host: bool = False) -> List[str]:
    """Resolve the preferred OpenSpec CLI command for the current host.

    Args:
        strict_powershell_host (bool): Raise when `openspec.ps1` exists but no
            PowerShell host is available on PATH.

    Returns:
        List[str]: Resolved local command argv, or an `npx @fission-ai/openspec` fallback.

    Raises:
        RuntimeError: When neither a local OpenSpec CLI nor npx fallback is available.
    """
    resolved = resolve_local_openspec_command(strict_powershell_host=strict_powershell_host)
    if resolved is not None:
        return resolved
    npx_openspec = resolve_npx_command(
        '@fission-ai/openspec',
        install_hint=(
            'Install OpenSpec CLI globally with `npm install -g @fission-ai/openspec` '
            'or ensure Node.js/npm is available so `npx --yes @fission-ai/openspec` can run.'
        ),
        required=False,
    )
    if npx_openspec is not None:
        return list(npx_openspec)
    raise RuntimeError(
        'OpenSpec CLI is not available. Install `@fission-ai/openspec` globally or ensure '
        '`npx --yes @fission-ai/openspec` can run on PATH.'
    )


def resolve_npx_command(
    package: str,
    *,
    exec_name: Optional[str] = None,
    install_hint: str,
    required: bool = True,
) -> Optional[Sequence[str]]:
    """Resolve an npx command for a package.

    Args:
        package (str): Package to execute.
        exec_name (Optional[str]): Explicit executable name.
        install_hint (str): Installation hint to display when missing.
        required (bool): When True, raise when npx is unavailable.

    Returns:
        Optional[Sequence[str]]: Command argv for subprocess execution.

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
    if not required:
        return None
    rows = [('Package', package)]
    if exec_name:
        rows.append(('Executable', exec_name))
    _emit_process_issue_report(
        'NPX Package Not Available',
        rows=rows,
        hint=install_hint,
    )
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


def decode_external_text(
    value: object,
    *,
    encoding: str = 'utf-8',
) -> str:
    """Decode one external boundary payload into text with best-effort UTF-8.

    Args:
        value (object): Payload to decode.
        encoding (str): Text encoding to use for byte payloads.

    Returns:
        str: Decoded text payload.
    """
    if value is None:
        return ''
    if isinstance(value, bytes):
        return value.decode(encoding, errors=EXTERNAL_TEXT_ERRORS)
    if isinstance(value, str):
        return value
    return str(value)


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
    stdout_value = stdout
    stderr_value = stderr
    if capture_output:
        stdout_value = subprocess.PIPE
        stderr_value = subprocess.PIPE
    run_kwargs: Dict[str, Any] = {
        'cwd': cwd_value,
        'env': env,
        'timeout': timeout,
        'universal_newlines': text,
        'encoding': encoding,
        'errors': errors,
        'stdout': stdout_value,
        'stderr': stderr_value,
    }
    if stdin is not None:
        run_kwargs['stdin'] = stdin
    if input_text is not None:
        run_kwargs['input'] = input_text
    return subprocess.run(  # noqa: S603
        list(command),
        check=check,
        **run_kwargs,
    )


class TimedCommandResult(object):
    """Timed command execution result."""

    __slots__ = ('argv', 'elapsed', 'returncode', 'stderr', 'stdout', 'timed_out')

    def __init__(
        self,
        *,
        argv: Tuple[str, ...],
        returncode: int,
        stdout: str,
        stderr: str,
        elapsed: float,
        timed_out: bool,
    ) -> None:
        """Initialize the timed command result.

        Args:
            argv (Tuple[str, ...]): Executed argv.
            returncode (int): Command return code.
            stdout (str): Captured stdout.
            stderr (str): Captured stderr.
            elapsed (float): Elapsed seconds.
            timed_out (bool): Whether the command timed out.
        """
        self.argv = argv
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.elapsed = elapsed
        self.timed_out = timed_out


def run_timed_command(
    command: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    timeout: Optional[float] = None,
    encoding: Optional[str] = None,
    errors: str = EXTERNAL_TEXT_ERRORS,
) -> TimedCommandResult:
    """Run a command and capture output with elapsed time.

    Args:
        command (Sequence[str]): Command argv to execute.
        cwd (Optional[Path]): Working directory.
        env (Optional[Dict[str, str]]): Environment override.
        timeout (Optional[float]): Timeout in seconds.
        encoding (Optional[str]): Encoding override for text capture.
        errors (str): Error handler for text decoding.

    Returns:
        TimedCommandResult: Captured output and elapsed time.
    """
    started = time.monotonic()
    try:
        result = run_command(
            command,
            cwd=cwd,
            env=env,
            capture_output=True,
            timeout=timeout,
            encoding=encoding,
            errors=errors,
        )
        elapsed = time.monotonic() - started
        return TimedCommandResult(
            argv=tuple(command),
            returncode=result.returncode,
            stdout=result.stdout or '',
            stderr=result.stderr or '',
            elapsed=elapsed,
            timed_out=False,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = time.monotonic() - started
        return TimedCommandResult(
            argv=tuple(command),
            returncode=124,
            stdout=_coerce_text(exc.stdout),
            stderr=_coerce_text(exc.stderr),
            elapsed=elapsed,
            timed_out=True,
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_process_issue_report(
    title: str,
    *,
    rows: Sequence[Tuple[str, object]],
    hint: Optional[str] = None,
) -> None:
    """Emit a compact human-facing process issue report.

    Args:
        title (str): Report title.
        rows (Sequence[Tuple[str, object]]): Summary rows.
        hint (Optional[str]): Optional remediation hint.
    """
    sections = [section_payload('Summary', rows=rows)]
    if hint:
        sections.append(section_payload('Hint', bullets=[hint]))
    emit_report(
        render_report_payload(title, sections),
        level='error',
        report_type='process_issue',
        report_title=title,
        report_sections=sections,
    )


def _coerce_text(value: object) -> str:
    return decode_external_text(value)


def _find_interpreter_sibling_executable(name: str) -> Optional[str]:
    executable_name = str(name or '').strip()
    if not executable_name:
        return None
    executable_dirs = []
    raw_parent = Path(sys.executable).expanduser().parent
    resolved_parent = Path(sys.executable).expanduser().resolve().parent
    for candidate_dir in (raw_parent, resolved_parent):
        if candidate_dir not in executable_dirs:
            executable_dirs.append(candidate_dir)
    for candidate_name in _interpreter_sibling_candidate_names(executable_name):
        for executable_dir in executable_dirs:
            candidate = executable_dir / candidate_name
            if candidate.is_file():
                return str(candidate)
    return None


def _interpreter_sibling_candidate_names(name: str) -> Tuple[str, ...]:
    candidates = [name]
    lowered = name.lower()
    if os.name == 'nt' and not lowered.endswith(('.exe', '.cmd', '.bat', '.com')):
        candidates.extend([name + '.exe', name + '.cmd'])
    ordered: List[str] = []
    for candidate in candidates:
        if candidate not in ordered:
            ordered.append(candidate)
    return tuple(ordered)
