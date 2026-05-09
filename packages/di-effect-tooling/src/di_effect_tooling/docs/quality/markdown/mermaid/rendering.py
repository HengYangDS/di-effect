"""Markdown Mermaid rendering quality runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.docs.quality.scan_runtime import run_simple_scan
from di_effect_tooling.lint.paths.markdown import MERMAID_CONFIG
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = Path('docs')
DEFAULT_CONFIG = MERMAID_CONFIG
DEFAULT_OUTPUT = Path(DOCS_ARTIFACTS.mermaid_dir)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    return run_simple_scan(args, title='Mermaid render')
