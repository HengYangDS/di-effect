"""MCP template loading helpers.

Responsibility: Load packaged MCP JSON templates.
Usage: Call load_template_text/load_shared_template_text for template content.
Boundary: Reads package resources only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.mcp.runtime.pkgdata_access import read_mcp_pkgdata_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_data_platform_shared_template_text',
    'load_docs_shared_template_text',
    'load_gitlab_shared_template_text',
    'load_memory_base_shared_template_text',
    'load_memory_shared_template_text',
    'load_shared_template_text',
    'load_skills_shared_template_text',
    'load_template_text',
    'load_youtrack_shared_template_text',
]

# ============================================================================
# Types and Constants
# ============================================================================

_TEMPLATE_FILE = 'mcp.json'
_SHARED_TEMPLATE_FILE = 'mcp.shared.json'
_DOCS_SHARED_TEMPLATE_FILE = 'mcp.docs.shared.json'
_MEMORY_BASE_SHARED_TEMPLATE_FILE = 'mcp.memory-base.shared.json'
_MEMORY_SHARED_TEMPLATE_FILE = 'mcp.memory.shared.json'
_SKILLS_SHARED_TEMPLATE_FILE = 'mcp.skills.shared.json'
_DATA_PLATFORM_SHARED_TEMPLATE_FILE = 'mcp.data-platform.shared.json'
_GITLAB_SHARED_TEMPLATE_FILE = 'mcp.gitlab.shared.json'
_YOUTRACK_SHARED_TEMPLATE_FILE = 'mcp.youtrack.shared.json'

# ============================================================================
# Public API
# ============================================================================


def load_template_text() -> str:
    """Return the default MCP template text.

    Returns:
        str: Default MCP template text.
    """
    return _load_resource_text(_TEMPLATE_FILE, required=True) or ''


def load_shared_template_text() -> Optional[str]:
    """Return the shared MCP template overlay text when available.

    Returns:
        Optional[str]: Shared MCP template overlay text.
    """
    return _load_resource_text(_SHARED_TEMPLATE_FILE, required=False)


def load_gitlab_shared_template_text() -> Optional[str]:
    """Return the GitLab-first shared template overlay text when available.

    Returns:
        Optional[str]: GitLab-first shared MCP overlay text.
    """
    return _load_resource_text(_GITLAB_SHARED_TEMPLATE_FILE, required=False)


def load_docs_shared_template_text() -> Optional[str]:
    """Return the docs shared template overlay text when available.

    Returns:
        Optional[str]: Docs shared MCP overlay text.
    """
    return _load_resource_text(_DOCS_SHARED_TEMPLATE_FILE, required=False)


def load_memory_shared_template_text() -> Optional[str]:
    """Return the memory shared template overlay text when available.

    Returns:
        Optional[str]: Memory shared MCP overlay text.
    """
    return _load_resource_text(_MEMORY_SHARED_TEMPLATE_FILE, required=False)


def load_memory_base_shared_template_text() -> Optional[str]:
    """Return the memory-base shared template overlay text when available.

    Returns:
        Optional[str]: Memory-base shared MCP overlay text.
    """
    return _load_resource_text(_MEMORY_BASE_SHARED_TEMPLATE_FILE, required=False)


def load_skills_shared_template_text() -> Optional[str]:
    """Return the skills shared template overlay text when available.

    Returns:
        Optional[str]: Skills shared MCP overlay text.
    """
    return _load_resource_text(_SKILLS_SHARED_TEMPLATE_FILE, required=False)


def load_data_platform_shared_template_text() -> Optional[str]:
    """Return the data-platform shared template overlay text when available.

    Returns:
        Optional[str]: Data-platform shared MCP overlay text.
    """
    return _load_resource_text(_DATA_PLATFORM_SHARED_TEMPLATE_FILE, required=False)


def load_youtrack_shared_template_text() -> Optional[str]:
    """Return the YouTrack shared template overlay text when available.

    Returns:
        Optional[str]: YouTrack shared MCP overlay text.
    """
    return _load_resource_text(_YOUTRACK_SHARED_TEMPLATE_FILE, required=False)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_resource_text(name: str, *, required: bool) -> Optional[str]:
    """Load a template resource as text.

    Args:
        name (str): Resource filename.
        required (bool): Whether the resource is required.

    Returns:
        Optional[str]: Resource text when available.
    """
    return read_mcp_pkgdata_text(
        name,
        required=required,
        missing_prefix='Missing MCP template resource',
    )
