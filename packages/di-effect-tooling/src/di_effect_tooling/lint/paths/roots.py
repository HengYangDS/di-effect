"""Lint root path constants.

Responsibility: own canonical lint root directories used by tooling modules.
Usage: imported by focused lint path constant modules and repo policy helpers.
Boundary: root path constants only; no tool-specific config filenames.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

LINT_DIR = Path('.config/lint')
PYTHON_LINT_DIR = LINT_DIR / 'python'
MARKDOWN_LINT_DIR = LINT_DIR / 'markdown'
PROSE_LINT_DIR = LINT_DIR / 'prose'
