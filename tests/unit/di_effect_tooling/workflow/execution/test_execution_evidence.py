"""Tests for di_effect_tooling.workflow.execution.primitives.evidence."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.workflow.execution.primitives.evidence import make_evidence_execute

# ============================================================================
# Private Helpers
# ============================================================================


class _StubEvidence:
    def __init__(self, returncode: int) -> None:
        self.returncode = returncode
        self.calls = []

    def run_command(self, command: object, env: object = None, cwd: object = None) -> object:  # noqa: ANN001 - test stub
        self.calls.append((tuple(command), env, cwd))
        return self.returncode


# ============================================================================
# Tests
# ============================================================================


def test_make_evidence_execute_delegates_command() -> None:
    evidence = _StubEvidence(returncode=7)
    execute = make_evidence_execute(evidence)
    code = execute(['python', '--version'], {'A': 'B'}, Path())
    assert code == 7
    assert evidence.calls == [(('python', '--version'), {'A': 'B'}, Path())]
