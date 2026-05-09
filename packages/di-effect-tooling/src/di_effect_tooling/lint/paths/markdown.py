"""Markdown lint config path constants.

Responsibility: own canonical Markdown lint config paths under the shared lint root.
Usage: imported by Markdown lint, mdformat, and Mermaid tooling.
Boundary: Markdown lint config constants only.
"""

# ============================================================================
# Imports
# ============================================================================

from .roots import MARKDOWN_LINT_DIR

# ============================================================================
# Types and Constants
# ============================================================================

MARKDOWNLINT_CONFIG = MARKDOWN_LINT_DIR / '.markdownlint-cli2.yaml'
MDFORMAT_CONFIG = MARKDOWN_LINT_DIR / 'mdformat.toml'
MERMAID_CONFIG = MARKDOWN_LINT_DIR / 'mermaid.json'
MERMAID_PUPPETEER_CONFIG = MARKDOWN_LINT_DIR / 'mermaid.puppeteer.json'
