"""Shared documentation content validation runtime.

Responsibility: define common defaults and dispatch helpers for content validation modules.
Usage: import from concrete ``docs.content`` validation modules.
Boundary: shared defaults and provider-neutral scan dispatch only; command binding stays in CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.docs.quality.scan_runtime import run_simple_scan

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = 'docs'
DEFAULT_INCLUDE_ARCHIVE = False
DEFAULT_INCLUDE_TRANSLATION_BACKUP = False
DEFAULT_EXCLUDE_DIRS = '_build,_generated,archive'
DEFAULT_ONLY_READMES = False
DEFAULT_REDIRECTS = 'docs/_meta/redirects.toml'
DEFAULT_BASELINE = None
DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')

# ============================================================================
# Public API
# ============================================================================


def run_content_scan(args: object, *, title: str) -> int:
    """Run one content validation scan with a concrete check title."""
    return run_simple_scan(args, title=title)
