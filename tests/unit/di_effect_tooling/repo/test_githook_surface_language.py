"""Regression coverage for active `.githooks` surface wording."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

_FORBIDDEN_TERMS = (
    re.compile(r'\bshim(?:s)?\b', re.IGNORECASE),
    re.compile(r'\bre-?export(?:s|ed|ing)?\b', re.IGNORECASE),
    re.compile(rf'\b{"legacy"}\b', re.IGNORECASE),
    re.compile(r'\bdeprecated\b', re.IGNORECASE),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _tracked_active_surfaces() -> tuple[Path, ...]:
    """Return tracked active `.githooks` code surfaces."""
    root = repository_root()
    python_surfaces = tuple(
        sorted(
            (
                path.relative_to(root)
                for path in (root / '.githooks').rglob('*.py')
                if path.is_file()
            ),
            key=lambda path: path.as_posix(),
        )
    )
    return (*GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS, *python_surfaces)


def _collect_forbidden_term_hits(path: Path) -> list[str]:
    """Return sorted residue-term hits for one tracked `.githooks` surface."""
    hits: list[str] = []
    lines = (repository_root() / path).read_text(encoding='utf-8').splitlines()

    for line_no, line in enumerate(lines, 1):
        hits.extend(
            f'{path.as_posix()}:{line_no}: {line.strip()}'
            for pattern in _FORBIDDEN_TERMS
            if pattern.search(line)
        )
    return hits


# ============================================================================
# Tests
# ============================================================================


def test_active_githook_surfaces_avoid_residue_wording() -> None:
    hits: list[str] = []

    for path in _tracked_active_surfaces():
        hits.extend(_collect_forbidden_term_hits(path))

    assert hits == []
