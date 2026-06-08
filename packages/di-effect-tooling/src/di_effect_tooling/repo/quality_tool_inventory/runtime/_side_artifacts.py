"""Quality-tool inventory side-artifact policy helpers.

Responsibility: detect and normalize deprecated or reserved inventory side artifacts.
Usage: import from the quality-tool inventory artifact runtime.
Boundary: side-artifact policy only; inventory payload and Markdown rendering stay in artifacts.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

_DEPRECATED_ARTIFACT_PATHS = (
    Path('docs/_generated/quality_tooling_inventory.host.md'),
    Path('docs/_generated/quality_tooling_inventory.json'),
)
_RETIRED_PLACEHOLDER_PATHS = (Path('docs/_static/.gitkeep'), Path('docs/_templates/.gitkeep'))
_RETIRED_PLACEHOLDER_DIRS = (Path('docs/_static'), Path('docs/_templates'))
_RESERVED_ARTIFACT_PATHS = (
    *_DEPRECATED_ARTIFACT_PATHS,
    *_RETIRED_PLACEHOLDER_PATHS,
    *_RETIRED_PLACEHOLDER_DIRS,
)
_RESERVED_ARTIFACT_TOKENS = frozenset(path.as_posix() for path in _RESERVED_ARTIFACT_PATHS)

# ============================================================================
# Public API
# ============================================================================


def collect_quality_tool_inventory_side_artifact_issues(root: Path) -> list[str]:
    """Return deprecated-artifact and retired-placeholder drift issues."""
    issues = [
        f'deprecated_artifact_present:{rel.as_posix()}'
        for rel in _DEPRECATED_ARTIFACT_PATHS
        if (root / rel).exists()
    ]
    issues.extend(
        f'retired_placeholder_present:{rel.as_posix()}'
        for rel in _RETIRED_PLACEHOLDER_PATHS
        if (root / rel).exists()
    )
    issues.extend(
        f'retired_placeholder_dir_present:{rel.as_posix()}'
        for rel in _RETIRED_PLACEHOLDER_DIRS
        if (root / rel).exists()
    )
    return issues


def normalize_quality_tool_inventory_side_artifacts(root: Path) -> None:
    """Remove deprecated inventory artifacts and retired placeholders."""
    for rel in _DEPRECATED_ARTIFACT_PATHS:
        path = root / rel
        if path.exists():
            path.unlink()
    for rel in _RETIRED_PLACEHOLDER_PATHS:
        path = root / rel
        if path.exists():
            path.unlink()
    for rel in _RETIRED_PLACEHOLDER_DIRS:
        path = root / rel
        if path.exists() and not any(path.iterdir()):
            path.rmdir()


def reserved_quality_tool_inventory_artifact_tokens() -> frozenset[str]:
    """Return repo-relative reserved side-artifact tokens."""
    return _RESERVED_ARTIFACT_TOKENS
