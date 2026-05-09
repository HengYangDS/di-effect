"""Regression coverage for active package-boundary surface wording."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List

# ============================================================================
# Test Data
# ============================================================================

_FORBIDDEN_TERMS = (
    re.compile(r'\bre-?export(?:s|ed|ing)?\b', re.IGNORECASE),
    re.compile(r'\bshim(?:s)?\b', re.IGNORECASE),
)
_TRACKED_ACTIVE_SURFACES = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/pre_commit/__init__.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking/reporting/__init__.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/gitlab/cli/__init__.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/authority/__init__.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/layout/githooks.py'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the current repository root."""
    return Path(__file__).resolve().parents[4]


def _collect_forbidden_term_hits(path: Path) -> List[str]:
    """Return sorted residue-term hits for one tracked package-boundary surface."""
    hits: List[str] = []
    lines = (_repo_root() / path).read_text(encoding='utf-8').splitlines()

    for line_no, line in enumerate(lines, 1):
        for pattern in _FORBIDDEN_TERMS:
            if pattern.search(line):
                hits.append(f'{path.as_posix()}:{line_no}: {line.strip()}')
    return hits


# ============================================================================
# Tests
# ============================================================================


def test_active_package_boundary_surfaces_avoid_reexport_and_shim_wording() -> None:
    hits: List[str] = []

    for path in _TRACKED_ACTIVE_SURFACES:
        hits.extend(_collect_forbidden_term_hits(path))

    assert hits == []
