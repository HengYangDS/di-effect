"""Tests for scripts.maintenance.process_lifecycle."""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
import time

from scripts.maintenance import process_lifecycle

# ============================================================================
# Tests
# ============================================================================


def test_pid_is_alive_current_process_true():
    assert process_lifecycle._pid_is_alive(os.getpid()) is True


def test_pid_is_alive_returns_false_after_process_exit():
    proc = subprocess.Popen([sys.executable, '-S', '-c', 'import time; time.sleep(0.1)'])  # noqa: S603
    pid = int(proc.pid)
    proc.wait(timeout=5)
    deadline = time.monotonic() + 2.0
    while time.monotonic() < deadline:
        if not process_lifecycle._pid_is_alive(pid):
            break
        time.sleep(0.05)
    assert process_lifecycle._pid_is_alive(pid) is False
