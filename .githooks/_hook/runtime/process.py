"""Shared hook subprocess helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _TextStreamProcess:
    """Started text subprocess with the guaranteed stdout stream."""

    proc: subprocess.Popen
    stdout: TextIO


def _process_kwargs(
    *,
    cwd: Optional[Path],
    env: Optional[Dict[str, str]],
) -> Dict[str, object]:
    """Return normalized subprocess keyword arguments for one hook command."""
    kwargs: Dict[str, object] = {}
    if cwd is not None:
        kwargs['cwd'] = str(cwd)
    if env is not None:
        kwargs['env'] = env
    return kwargs


def _run_result(
    command: Sequence[str],
    *,
    check: bool = False,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    text: bool = False,
    capture: bool = True,
) -> subprocess.CompletedProcess:
    """Run one subprocess command and return the completed-process payload."""
    kwargs = _process_kwargs(cwd=cwd, env=env)
    if text:
        kwargs['universal_newlines'] = True
    if capture:
        kwargs['stdout'] = subprocess.PIPE
        kwargs['stderr'] = subprocess.PIPE
    return subprocess.run(list(command), check=check, **kwargs)


def _start_text_stream(
    command: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    stderr: object = subprocess.STDOUT,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    bufsize: int = 1,
) -> _TextStreamProcess:
    """Start one line-buffered text subprocess at the canonical hook boundary."""
    kwargs = _process_kwargs(cwd=cwd, env=env)
    kwargs.update(
        {
            'stdout': subprocess.PIPE,
            'stderr': stderr,
            'universal_newlines': True,
            'encoding': encoding,
            'errors': errors,
            'bufsize': bufsize,
        }
    )
    proc = subprocess.Popen(list(command), **kwargs)
    stdout = proc.stdout
    if stdout is None:
        raise RuntimeError('Expected stdout pipe for streamed hook subprocess')
    return _TextStreamProcess(proc=proc, stdout=cast(TextIO, stdout))


def _run_command(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
    capture: bool = False,
) -> int:
    """Run one subprocess command and return only its exit code."""
    result = _run_result(
        command,
        cwd=cwd,
        env=env,
        capture=capture,
    )
    return int(result.returncode)


def _run_capture(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
) -> Tuple[int, str, str]:
    """Run one subprocess command and capture text output deterministically."""
    result = _run_result(
        command,
        cwd=cwd,
        env=env,
        text=True,
        capture=True,
    )
    return int(result.returncode), str(result.stdout or ''), str(result.stderr or '')


def _git_executable(*, which: Callable[[str], Optional[str]]) -> str:
    """Return the resolved git executable path or the default binary name."""
    git_path = which('git')
    return git_path or 'git'
