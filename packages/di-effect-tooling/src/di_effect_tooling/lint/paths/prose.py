"""Prose lint config path constants.

Responsibility: own canonical prose lint config paths under the shared lint root.
Usage: imported by prose-quality tooling and doc checks.
Boundary: prose lint config constants only.
"""

# ============================================================================
# Imports
# ============================================================================

from .roots import PROSE_LINT_DIR

# ============================================================================
# Types and Constants
# ============================================================================

VALE_CONFIG = PROSE_LINT_DIR / 'vale.ini'
CODESPELL_CONFIG = PROSE_LINT_DIR / 'codespell.ini'
