"""Repo test runtime policy helpers (SSOT).

Responsibility: Load pytest addopts and coverage policy from root pyproject.
Usage: Import load_test_runtime_policy() for repo test/runtime tooling.
Boundary: Reads root pyproject.toml only; no writes or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.root_pyproject import find_repo_pyproject_mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TestRuntimePolicy',
    'load_test_runtime_policy',
]

# ============================================================================
# Types
# ============================================================================


@frozen
class TestRuntimePolicy:
    """Normalized test runtime policy."""

    pytest_addopts: Optional[str]
    coverage_sources: Tuple[str, ...]
    coverage_fail_under: Optional[float]
    coverage_precision: Optional[int]


TestRuntimePolicy.__test__ = False


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_coverage_sources(value: object) -> Tuple[str, ...]:
    """Return normalized coverage source modules."""
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, str))


def _empty_test_runtime_policy() -> TestRuntimePolicy:
    """Return an empty test runtime policy."""
    return TestRuntimePolicy(
        pytest_addopts=None,
        coverage_sources=(),
        coverage_fail_under=None,
        coverage_precision=None,
    )


def _load_pytest_addopts(tool: dict) -> Optional[str]:
    """Return pytest addopts when configured."""
    pytest = tool.get('pytest')
    if not isinstance(pytest, dict):
        return None
    ini_options = pytest.get('ini_options')
    if not isinstance(ini_options, dict):
        return None
    addopts = ini_options.get('addopts')
    return addopts if isinstance(addopts, str) else None


def _load_coverage_policy(tool: dict) -> Tuple[Tuple[str, ...], Optional[float], Optional[int]]:
    """Return normalized coverage runtime policy."""
    coverage = tool.get('coverage')
    if not isinstance(coverage, dict):
        return (), None, None

    coverage_sources: Tuple[str, ...] = ()
    run = coverage.get('run')
    if isinstance(run, dict):
        coverage_sources = _normalize_coverage_sources(run.get('source'))

    coverage_fail_under: Optional[float] = None
    coverage_precision: Optional[int] = None
    report = coverage.get('report')
    if isinstance(report, dict):
        fail_under = report.get('fail_under')
        precision = report.get('precision')
        if isinstance(fail_under, (int, float)):
            coverage_fail_under = float(fail_under)
        if isinstance(precision, int):
            coverage_precision = precision
    return coverage_sources, coverage_fail_under, coverage_precision


# ============================================================================
# Public API
# ============================================================================


def load_test_runtime_policy(root: Path) -> TestRuntimePolicy:
    """Return normalized test runtime policy from root pyproject."""
    tool = find_repo_pyproject_mapping(root, path=('tool',))
    if tool is None:
        return _empty_test_runtime_policy()

    coverage_sources, coverage_fail_under, coverage_precision = _load_coverage_policy(tool)

    return TestRuntimePolicy(
        pytest_addopts=_load_pytest_addopts(tool),
        coverage_sources=coverage_sources,
        coverage_fail_under=coverage_fail_under,
        coverage_precision=coverage_precision,
    )
