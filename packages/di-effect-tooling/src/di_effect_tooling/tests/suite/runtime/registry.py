"""Default test-suite registry-sync helpers.

Responsibility: run tracked registry-sync steps before the managed test suite starts.
Usage: import from suite runtime orchestration when registry convergence is enabled.
Boundary: registry-sync orchestration only; suite option parsing stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)
from di_effect_tooling.workflow.execution.primitives.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_steps_serial

# ============================================================================
# Public API
# ============================================================================


def run_registry_sync(env: dict, root: Path, evidence: EvidenceSession) -> int:
    """Run tracked registry-sync steps before one suite execution."""
    steps = [
        {
            'label': 'Validating policy registry',
            'command': build_repo_governance_check_command(
                'policy-registry',
                python_executable=sys.executable,
            ),
        },
    ]
    execute = make_evidence_execute(evidence)
    return run_labeled_steps_serial(
        steps,
        cwd=root,
        env=env,
        emit=evidence.emit,
        execute=execute,
    )
