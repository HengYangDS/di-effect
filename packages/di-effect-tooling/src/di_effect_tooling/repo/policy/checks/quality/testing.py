"""Repo testing policy helpers (SSOT).

Responsibility: Load pytest addopts and coverage policy from root pyproject.
Usage: Import load_testing_policy() for repo testing tooling.
Boundary: Reads root pyproject.toml only; no writes or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.config.pyproject import collect_pyproject_str_tuple
from di_effect_tooling.repo.config.pyproject import find_repo_pyproject_mapping

# ============================================================================
# Public API
# ============================================================================


@frozen
class TestingPolicy:
    """Normalized testing policy."""

    __test__ = False

    pytest_addopts: Optional[str]
    coverage_sources: Tuple[str, ...]
    coverage_fail_under: Optional[float]
    coverage_precision: Optional[int]


def load_testing_policy(root: Path) -> TestingPolicy:
    """Return normalized testing policy from root pyproject."""
    tool = find_repo_pyproject_mapping(root, path=('tool',))
    if tool is None:
        return _empty_testing_policy()

    coverage_sources, coverage_fail_under, coverage_precision = _load_coverage_policy(tool)

    return TestingPolicy(
        pytest_addopts=_load_pytest_addopts(tool),
        coverage_sources=coverage_sources,
        coverage_fail_under=coverage_fail_under,
        coverage_precision=coverage_precision,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _empty_testing_policy() -> TestingPolicy:
    return TestingPolicy(
        pytest_addopts=None,
        coverage_sources=(),
        coverage_fail_under=None,
        coverage_precision=None,
    )


def _load_pytest_addopts(tool: dict) -> Optional[str]:
    pytest = tool.get('pytest')
    if not isinstance(pytest, dict):
        return None
    ini_options = pytest.get('ini_options')
    if not isinstance(ini_options, dict):
        return None
    addopts = ini_options.get('addopts')
    return addopts if isinstance(addopts, str) else None


def _load_coverage_policy(tool: dict) -> Tuple[Tuple[str, ...], Optional[float], Optional[int]]:
    coverage = tool.get('coverage')
    if not isinstance(coverage, dict):
        return (), None, None

    coverage_sources: Tuple[str, ...] = ()
    run = coverage.get('run')
    if isinstance(run, dict):
        coverage_sources = collect_pyproject_str_tuple(run.get('source'))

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
