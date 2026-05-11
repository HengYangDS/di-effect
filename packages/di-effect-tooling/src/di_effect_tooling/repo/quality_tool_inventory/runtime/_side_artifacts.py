"""Quality-tool inventory side-artifact policy helpers.

Responsibility: detect and normalize deprecated or reserved inventory side artifacts.
Usage: import from the quality-tool inventory artifact runtime.
Boundary: side-artifact policy only; inventory payload and Markdown rendering stay in artifacts.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import FrozenSet
from typing import List

from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_output

# ============================================================================
# Types and Constants
# ============================================================================

_DEPRECATED_ARTIFACT_PATHS = (
    Path('docs/_generated/quality_tooling_inventory.host.md'),
    Path('docs/_generated/quality_tooling_inventory.json'),
)
_PLACEHOLDER_PATHS = (Path('docs/_static/.gitkeep'), Path('docs/_templates/.gitkeep'))
_RESERVED_ARTIFACT_PATHS = (*_DEPRECATED_ARTIFACT_PATHS, *_PLACEHOLDER_PATHS)
_RESERVED_ARTIFACT_TOKENS = frozenset(path.as_posix() for path in _RESERVED_ARTIFACT_PATHS)

# ============================================================================
# Public API
# ============================================================================


def collect_quality_tool_inventory_side_artifact_issues(root: Path) -> List[str]:
    """Return deprecated-artifact and placeholder drift issues."""
    issues = [
        f'deprecated_artifact_present:{rel.as_posix()}'
        for rel in _DEPRECATED_ARTIFACT_PATHS
        if (root / rel).exists()
    ]
    issues.extend(
        (
            f'missing_placeholder:{rel.as_posix()}'
            if not path.exists()
            else f'placeholder_not_empty:{rel.as_posix()}'
        )
        for rel in _PLACEHOLDER_PATHS
        for path in (root / rel,)
        if not path.exists() or path.stat().st_size > 0
    )
    return issues


def normalize_quality_tool_inventory_side_artifacts(root: Path) -> None:
    """Remove deprecated inventory artifacts and restore tracked placeholders."""
    for rel in _DEPRECATED_ARTIFACT_PATHS:
        path = root / rel
        if path.exists():
            path.unlink()
    for rel in _PLACEHOLDER_PATHS:
        write_text_output(root, rel, '', encoding='utf-8')


def reserved_quality_tool_inventory_artifact_tokens() -> FrozenSet[str]:
    """Return repo-relative reserved side-artifact tokens."""
    return _RESERVED_ARTIFACT_TOKENS
