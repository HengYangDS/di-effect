"""Coverage auto-start hook for subprocesses.

This is a no-op unless COVERAGE_PROCESS_START is set in the environment.
"""

import os


def _start_coverage() -> None:
    if not os.environ.get("COVERAGE_PROCESS_START"):
        return
    try:
        import coverage
    except Exception:
        return
    try:
        coverage.process_startup()
    except Exception:
        return


_start_coverage()
