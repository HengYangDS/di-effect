"""Evidence adapters for workflow step execution.

Responsibility: Bridge workflow step executors to EvidenceSession command logging.
Usage: Build an execute callback and pass it into workflow step helpers.
Boundary: Adapter only; delegates command execution to the evidence session.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence

from typing_extensions import Protocol

# ============================================================================
# Types and Constants
# ============================================================================

_StepExecuteFn = Callable[[Sequence[str], Optional[Mapping[str, str]], Path], int]


class _EvidenceCommandRunner(Protocol):
    def run_command(
        self,
        command: Sequence[str],
        *,
        env: Optional[Mapping[str, str]],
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
        env: Optional[Mapping[str, str]],
        cwd: Path,
    ) -> int:
        return evidence.run_command(command, env=env, cwd=cwd)

    return _execute
