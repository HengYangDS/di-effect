"""Runtime helper functions for autonomous evolve workflow."""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import List
from typing import Optional

from di_effect_tooling.process.commands import run_command

# ============================================================================
# Helpers
# ============================================================================


def _safe_id(value: Optional[str]) -> str:
    """Return safe ID."""
    if not value:
        return 'autonomous'
    cleaned: List[str] = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            cleaned.append(ch)
        else:
            cleaned.append('_')
    candidate = ''.join(cleaned).strip('_')
    return candidate or 'autonomous'


def _git_status() -> List[str]:
    """Return git status."""
    try:
        result = run_command(['git', 'status', '--porcelain'], capture_output=True)
    except OSError:
        return []
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def _should_step(skip: bool, default: bool) -> bool:
    """Return whether step."""
    return default and not skip


def _build_policy_command(mode: str) -> List[str]:
    """Build policy command."""
    command = [sys.executable, 'scripts/run/run_policy.py']
    if mode == 'fast':
        command.append('--fast')
    elif mode == 'changed':
        command.append('--changed-only')
    return command


def _build_test_command(mode: str) -> Optional[List[str]]:
    """Build test command."""
    if mode == 'none':
        return None
    command = [sys.executable, 'scripts/run/run_tests.py']
    if mode == 'fast':
        command.append('--fast')
    return command
