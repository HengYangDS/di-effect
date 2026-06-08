"""Evidence adapters for workflow step execution.

Responsibility: Bridge workflow step executors to EvidenceSession command logging.
Usage: Build an execute callback and pass it into workflow step helpers.
Boundary: Adapter only; delegates command execution to the evidence session.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

# ============================================================================
# Definition Bindings
# ============================================================================

_StepExecuteFn = Callable[[Sequence[str], Mapping[str, str] | None, Path], int]


class _EvidenceCommandRunner(Protocol):
    def run_command(
        self,
        command: Sequence[str],
        *,
        env: Mapping[str, str] | None,
        cwd: Path,
    ) -> int:
        """Run one command with evidence capture."""


# ============================================================================
# Public API
# ============================================================================


def make_evidence_execute(evidence: _EvidenceCommandRunner) -> _StepExecuteFn:
    """Return a step execute function backed by ``evidence.run_command``."""

    def _execute(
        command: Sequence[str],
        env: Mapping[str, str] | None,
        cwd: Path,
    ) -> int:
        return evidence.run_command(command, env=env, cwd=cwd)

    return _execute
