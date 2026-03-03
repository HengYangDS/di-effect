"""Evidence adapters for workflow step execution.

Responsibility: Bridge workflow step executors to EvidenceSession command logging.
Usage: Build an execute callback and pass it into workflow step helpers.
Boundary: Adapter only; delegates command execution to the evidence session.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

# ============================================================================
# Exports
# ============================================================================

__all__ = ['make_evidence_execute']

# ============================================================================
# Types and Constants
# ============================================================================

_StepExecuteFn = Callable[[Sequence[str], Optional[Mapping[str, str]], Path], int]

# ============================================================================
# Public API
# ============================================================================


def make_evidence_execute(evidence: Any) -> _StepExecuteFn:
    """Return a step execute function backed by ``evidence.run_command``.

    Args:
        evidence (Any): Evidence session object with ``run_command``.

    Returns:
        _StepExecuteFn: Execution callback for workflow step helpers.
    """

    def _execute(
        command: Sequence[str],
        env: Optional[Mapping[str, str]],
        cwd: Path,
    ) -> int:
        return cast(int, evidence.run_command(command, env=env, cwd=cwd))

    return _execute
