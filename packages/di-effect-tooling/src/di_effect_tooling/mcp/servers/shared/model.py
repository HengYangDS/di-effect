"""MCP server shared path models.

Responsibility: define immutable data containers used by MCP server support code.
Usage: imported by path and runtime owners.
Boundary: models only; path resolution and process behavior live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen(slots=True)
class RepoPaths:
    """Container for repo path roots used by MCP servers."""

    root: Path
    docs_root: Path
    rules_root: Path
    runbook_registry: Path
