"""Process command execution helpers.

Responsibility: execute subprocess commands through the canonical repository boundary.
Usage: import ``run_command(...)`` from command, git, repo, or script layers that need raw dispatch.
Boundary: command execution only; result accessors and timed wrappers stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Union
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.process.commands.argv import repo_local_di_effect_executable
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Types and Constants
# ============================================================================

_RUN_COMMAND_OPTION_KEYS = frozenset(
    {
        'cwd',
        'env',
        'stdin',
        'stdout',
        'stderr',
        'check',
        'capture_output',
        'timeout',
        'text',
        'encoding',
        'errors',
        'input',
    }
)
_StreamTarget = Union[int, TextIO]
_InputPayload = Union[str, bytes]

# ============================================================================
# Public API
# ============================================================================


@frozen(slots=True)
class CommandRunConfig:
    """Canonical subprocess execution options."""

    cwd: Optional[Path] = None
    env: Optional[Dict[str, str]] = None
    stdin: Optional[_StreamTarget] = None
    stdout: Optional[_StreamTarget] = None
    stderr: Optional[_StreamTarget] = None
    check: bool = False
    capture_output: bool = False
    timeout: Optional[float] = None
    text: bool = True
    encoding: Optional[str] = None
    errors: Optional[str] = None
    input: Optional[_InputPayload] = None


@frozen
class StartedTextCommand:
    """Started text subprocess with the guaranteed stdout stream."""

    proc: subprocess.Popen
    stdout: TextIO


def run_command(
    command: Sequence[str],
    *,
    config: Optional[CommandRunConfig] = None,
    **kwargs: object,
) -> subprocess.CompletedProcess:
    """Run a subprocess command and return the completed process."""
    resolved_config = _resolve_run_command_config(config=config, kwargs=kwargs)
    _validate_run_command_config(resolved_config)
    run_kwargs = _subprocess_run_kwargs(resolved_config)
    check = bool(run_kwargs.pop('check'))
    return subprocess.run(
        _normalize_command_argv(command, cwd=resolved_config.cwd),
        check=check,
        **cast(Any, run_kwargs),
    )


def start_text_command(
    command: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    stderr: object = subprocess.STDOUT,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    bufsize: int = 1,
) -> StartedTextCommand:
    """Start one line-buffered text subprocess at the canonical execution boundary."""
    proc = subprocess.Popen(
        _normalize_command_argv(command, cwd=cwd),
        cwd=_process_cwd(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=_stream_target(stderr),
        universal_newlines=True,
        encoding=encoding,
        errors=errors,
        bufsize=bufsize,
    )
    stdout = proc.stdout
    if stdout is None:
        raise RuntimeError('Expected stdout pipe for text command stream')
    return StartedTextCommand(proc=proc, stdout=cast(TextIO, stdout))


def start_detached_command(
    command: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    stdin: object = subprocess.DEVNULL,
    stdout: object = subprocess.DEVNULL,
    stderr: object = subprocess.DEVNULL,
) -> subprocess.Popen:
    """Start one detached subprocess at the canonical execution boundary."""
    return subprocess.Popen(
        _normalize_command_argv(command, cwd=cwd),
        cwd=_process_cwd(cwd),
        env=env,
        stdin=_stream_target(stdin),
        stdout=_stream_target(stdout),
        stderr=_stream_target(stderr),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _process_cwd(cwd: Optional[Path]) -> Optional[str]:
    return str(cwd) if cwd is not None else None


def _subprocess_run_kwargs(config: CommandRunConfig) -> Dict[str, object]:
    kwargs: Dict[str, object] = {
        'cwd': _process_cwd(config.cwd),
        'env': config.env,
        'input': config.input,
        'stdout': _stdout_target(config),
        'stderr': _stderr_target(config),
        'timeout': config.timeout,
        'universal_newlines': config.text,
        'encoding': config.encoding,
        'errors': config.errors,
        'check': config.check,
    }
    if config.input is None or config.stdin is not None:
        kwargs['stdin'] = config.stdin
    return kwargs


def _normalize_command_argv(command: Sequence[str], *, cwd: Optional[Path]) -> List[str]:
    argv = list(command)
    if not argv or argv[0] != COMMAND_PLANE_PUBLIC_ENTRYPOINT:
        return argv
    base = cwd if cwd is not None else Path.cwd()
    candidate = repo_local_di_effect_executable(base)
    if candidate.is_file() and os.access(candidate, os.X_OK):
        argv[0] = str(candidate)
    return argv


def _resolve_run_command_config(
    *,
    config: Optional[CommandRunConfig],
    kwargs: Dict[str, object],
) -> CommandRunConfig:
    if config is not None and kwargs:
        raise TypeError('run_command() does not accept config with additional keyword overrides')
    unexpected = tuple(sorted(set(kwargs).difference(_RUN_COMMAND_OPTION_KEYS)))
    if unexpected:
        label = 'keyword argument' if len(unexpected) == 1 else 'keyword arguments'
        message = 'run_command() got unexpected {}: {}'.format(
            label,
            ', '.join(unexpected),
        )
        raise TypeError(message)
    if config is not None:
        return config
    return CommandRunConfig(
        cwd=_optional_path(kwargs.get('cwd')),
        env=_optional_env(kwargs.get('env')),
        stdin=_optional_stream(kwargs.get('stdin')),
        stdout=_optional_stream(kwargs.get('stdout')),
        stderr=_optional_stream(kwargs.get('stderr')),
        check=_bool_value(kwargs.get('check'), default=False),
        capture_output=_bool_value(kwargs.get('capture_output'), default=False),
        timeout=_optional_timeout(kwargs.get('timeout')),
        text=_bool_value(kwargs.get('text'), default=True),
        encoding=_optional_str(kwargs.get('encoding')),
        errors=_optional_str(kwargs.get('errors')),
        input=_optional_input(kwargs.get('input')),
    )


def _validate_run_command_config(config: CommandRunConfig) -> None:
    if config.capture_output and (config.stdout is not None or config.stderr is not None):
        raise ValueError('capture_output cannot be used with stdout/stderr')
    if config.input is not None and config.stdin is not None:
        raise ValueError('input cannot be used with stdin')
    if not config.text and (config.encoding is not None or config.errors is not None):
        raise ValueError('encoding/errors require text=True')


def _stdout_target(config: CommandRunConfig) -> Optional[_StreamTarget]:
    if config.capture_output:
        return subprocess.PIPE
    return config.stdout


def _stderr_target(config: CommandRunConfig) -> Optional[_StreamTarget]:
    if config.capture_output:
        return subprocess.PIPE
    return config.stderr


def _optional_path(value: object) -> Optional[Path]:
    if value is None:
        return None
    return value if isinstance(value, Path) else Path(str(value))


def _optional_env(value: object) -> Optional[Dict[str, str]]:
    if value is None:
        return None
    if not isinstance(value, MappingABC):
        raise TypeError('run_command() env must be a mapping')
    mapping = cast(Mapping[object, object], value)
    return {str(key): str(item) for key, item in mapping.items()}


def _optional_stream(value: object) -> Optional[_StreamTarget]:
    if value is None:
        return None
    return _stream_target(value)


def _stream_target(value: object) -> _StreamTarget:
    if isinstance(value, int):
        return value
    return cast(TextIO, value)


def _bool_value(value: object, *, default: bool) -> bool:
    return default if value is None else bool(value)


def _optional_timeout(value: object) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float)):
        return float(value)
    return float(str(value).strip())


def _optional_str(value: object) -> Optional[str]:
    if value is None:
        return None
    return str(value)


def _optional_input(value: object) -> Optional[_InputPayload]:
    if value is None:
        return None
    if isinstance(value, bytes):
        return value
    return str(value)
