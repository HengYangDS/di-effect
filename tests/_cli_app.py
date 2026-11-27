"""Shared helper for running a Cyclopts app in tests."""

# ============================================================================
# Imports
# ============================================================================

import io
from collections.abc import Sequence
from contextlib import redirect_stderr
from contextlib import redirect_stdout

from attrs import frozen
from cyclopts import App

from di_effect_cli.errors import run_app

# ============================================================================
# Public API
# ============================================================================


@frozen
class CliResult:
    """Exit code and captured streams of one CLI run."""

    exit_code: int
    stdout: str
    stderr: str

    @property
    def output(self) -> str:
        """Return everything the run wrote: stdout followed by stderr."""
        return self.stdout + self.stderr


def invoke(app: App, args: Sequence[str]) -> CliResult:
    """Run one app the way the console entry does and capture what it writes."""
    stdout, stderr = io.StringIO(), io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        exit_code = run_app(app, args)
    return CliResult(exit_code, stdout.getvalue(), stderr.getvalue())
