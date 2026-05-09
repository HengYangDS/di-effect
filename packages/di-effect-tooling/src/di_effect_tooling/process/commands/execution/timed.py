"""Timed process command helpers.

Responsibility: execute commands with elapsed-time capture and timeout normalization.
Usage: import from workflow, temporal, matrix, or smoke flows that need timed command results.
Boundary: timed execution only; raw command dispatch and result accessors stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import time
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import define
from di_effect_tooling.process.commands.results.access import EXTERNAL_TEXT_ERRORS
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.access import decode_external_text

from .run import run_command

# ============================================================================
# Public API
# ============================================================================


@define(slots=True)
class TimedCommandResult:
    """Timed command execution result."""

    argv: Tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str
    elapsed: float
    timed_out: bool


def run_timed_command(
    command: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    timeout: Optional[float] = None,
    encoding: Optional[str] = None,
    errors: str = EXTERNAL_TEXT_ERRORS,
) -> TimedCommandResult:
    """Run a command and capture output with elapsed time."""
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
            returncode=command_exit_code(result),
            stdout=command_stdout(result),
            stderr=command_stderr(result),
            elapsed=elapsed,
            timed_out=False,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = time.monotonic() - started
        return TimedCommandResult(
            argv=tuple(command),
            returncode=124,
            stdout=decode_external_text(exc.stdout),
            stderr=decode_external_text(exc.stderr),
            elapsed=elapsed,
            timed_out=True,
        )
