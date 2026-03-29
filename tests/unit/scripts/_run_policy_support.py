"""Private support helpers for run_policy tests.

Responsibility: hold small reusable test doubles for run_policy tests.
Usage: imported by sibling run_policy test modules only.
Boundary: no assertions or pytest fixtures; pure test support.
"""

# ============================================================================
# Helpers
# ============================================================================


class _FakeEvidence:
    def __init__(self, evidence_dir=None):
        self.lines = []
        self.evidence_dir = evidence_dir
        self.latest = []
        self.closed = []

    def emit(self, line):  # noqa: ANN001
        self.lines.append(str(line))

    def run_command(self, _command, env=None, cwd=None):  # noqa: ANN001
        _ = (env, cwd)
        return 0

    def record_latest(self, name, extra=None):  # noqa: ANN001
        self.latest.append((name, extra))

    def close(self, status, exit_code):  # noqa: ANN001
        self.closed.append((status, exit_code))
