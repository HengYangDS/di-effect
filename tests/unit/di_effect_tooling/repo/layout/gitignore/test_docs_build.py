"""Tests for docs-build gitignore contract."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from uuid import uuid4

from di_effect_foundation.stdlib.pathlib import unlink_missing_ok
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Test Data
# ============================================================================

REPO_ROOT = resolve_repo_root(Path(__file__))
DOCS_BUILD_ROOT = (
    REPO_ROOT / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'docs' / 'build'
)
DOCS_BUILD_OUTPUT_ROOT = REPO_ROOT / 'docs' / '_build'

# ============================================================================
# Private Helpers
# ============================================================================


def _check_ignore(path: Path) -> subprocess.CompletedProcess:
    """Run one git-ignore probe for a repo-relative path."""
    return run_command(
        ['git', 'check-ignore', '-v', path.relative_to(REPO_ROOT).as_posix()],
        check=False,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )


# ============================================================================
# Tests
# ============================================================================


def test_docs_build_python_surfaces_are_tracked() -> None:
    for name in ('__init__.py', 'control.py'):
        completed = _check_ignore(DOCS_BUILD_ROOT / name)
        assert completed.returncode == 1, (
            f'docs-build Python surface is unexpectedly ignored for {name}:\n'
            f'stdout:\n{completed.stdout}\n'
            f'stderr:\n{completed.stderr}'
        )


def test_docs_build_non_python_artifacts_remain_ignored() -> None:
    probe = DOCS_BUILD_OUTPUT_ROOT / f'tmp_gitignore_probe_{uuid4().hex}.txt'
    probe.parent.mkdir(parents=True, exist_ok=True)
    probe.write_text('probe\n', encoding='utf-8')
    try:
        completed = _check_ignore(probe)
        assert completed.returncode == 0, (
            'docs-build non-Python artifact unexpectedly tracked:\n'
            f'stdout:\n{completed.stdout}\n'
            f'stderr:\n{completed.stderr}'
        )
        assert 'docs/_build/' in completed.stdout
    finally:
        unlink_missing_ok(probe)
