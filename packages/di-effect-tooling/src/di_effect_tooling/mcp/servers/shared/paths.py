"""MCP server repo path resolution.

Responsibility: build repo path containers for MCP server callbacks.
Usage: server callbacks call build_repo_paths() after CLI argument normalization.
Boundary: path construction only; callback routing and checkout drift checks live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.mcp.servers.shared.model import RepoPaths
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def build_repo_paths(root: Optional[Path] = None) -> RepoPaths:
    """Build repo path roots for MCP servers."""
    root_path = (root or repo_root()).resolve()
    return RepoPaths(
        root=root_path,
        docs_root=root_path / 'docs',
        rules_root=root_path / 'rules',
        runbook_registry=root_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md',
    )
