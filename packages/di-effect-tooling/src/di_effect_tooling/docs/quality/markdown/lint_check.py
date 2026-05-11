"""Markdown lint check runtime."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.docs.quality.scan_runtime import run_simple_scan
from di_effect_tooling.lint.paths.markdown import MARKDOWNLINT_CONFIG

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CONFIG = MARKDOWNLINT_CONFIG

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    return run_simple_scan(args, title='Markdown lint')
