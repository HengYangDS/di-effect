"""Regression coverage for direct script entrypoint bootstrap ordering."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]
ENTRYPOINTS = (
    'scripts/generate/generate_quality_tool_inventory.py',
    'scripts/maintenance/gitlab_ci_validation.py',
    'scripts/maintenance/hosted_ci_validation.py',
    'scripts/run/run_ci_pipeline.py',
    'scripts/run/run_quality_advisory_audits.py',
)

# ============================================================================
# Tests
# ============================================================================


def test_direct_script_entrypoints_load_with_help() -> None:
    for rel_path in ENTRYPOINTS:
        completed = subprocess.run(
            [sys.executable, rel_path, '--help'],
            check=False,
            cwd=REPO_ROOT,
            timeout=20,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        assert completed.returncode == 0, (
            'direct script entrypoint failed for {0}:\nstdout:\n{1}\nstderr:\n{2}'.format(
                rel_path,
                completed.stdout,
                completed.stderr,
            )
        )
        assert 'Usage' in completed.stdout
