"""Tests for autonomy container bootstrap."""

# ============================================================================
# Imports
# ============================================================================

import os

from di_effect_tooling.repo.autonomy.container.__main__ import run_bootstrap
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Tests
# ============================================================================


def test_run_bootstrap_prepares_repo_pythonpath_without_exec() -> None:
    env = {}

    assert run_bootstrap(('python', '-c', 'pass'), env=env) == 0

    entries = str(env['PYTHONPATH']).split(os.pathsep)
    assert str(repo_root()) in entries
    assert any(entry.endswith('packages/di-effect-tooling/src') for entry in entries)
