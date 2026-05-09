"""Documentation heading-numbering validation runtime.

Responsibility: own one concrete documentation content check surface.
Usage: imported by ``di_effect_tooling.docs.checks.commands.content`` command bindings.
Boundary: check-specific defaults and scan dispatch only; shared scan helpers live in runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.content.runtime as content_runtime

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = content_runtime.DEFAULT_ROOT
DEFAULT_INCLUDE_ARCHIVE = content_runtime.DEFAULT_INCLUDE_ARCHIVE
DEFAULT_INCLUDE_TRANSLATION_BACKUP = content_runtime.DEFAULT_INCLUDE_TRANSLATION_BACKUP
DEFAULT_EXCLUDE_DIRS = content_runtime.DEFAULT_EXCLUDE_DIRS
DEFAULT_ONLY_READMES = content_runtime.DEFAULT_ONLY_READMES
DEFAULT_REDIRECTS = content_runtime.DEFAULT_REDIRECTS
DEFAULT_BASELINE = content_runtime.DEFAULT_BASELINE
DEFAULT_REGISTRY = Path(content_runtime.DEFAULT_REGISTRY)
_CHECK_TITLE = 'Documentation heading-numbering validation'

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run this content validation scan."""
    return content_runtime.run_content_scan(args, title=_CHECK_TITLE)
