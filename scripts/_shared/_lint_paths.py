"""Shared lint configuration paths.

Responsibility: centralize lint config locations for repo scripts.
Usage: import in lint and policy scripts to resolve config paths.
Boundary: does not validate file existence or perform I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BANDIT_CONFIG',
    'CODESPELL_CONFIG',
    'DOCSTR_COVERAGE_CONFIG',
    'DOCSTR_COVERAGE_STRICT_CONFIG',
    'IMPORT_LINTER_CONFIG',
    'LINT_DIR',
    'MARKDOWNLINT_CONFIG',
    'MDFORMAT_CONFIG',
    'MERMAID_CONFIG',
    'VALE_CONFIG',
]

# ============================================================================
# Config
# ============================================================================

LINT_DIR = Path('.config/lint')

BANDIT_CONFIG = LINT_DIR / 'python-bandit.toml'
IMPORT_LINTER_CONFIG = LINT_DIR / 'python-import-linter.ini'
DOCSTR_COVERAGE_CONFIG = LINT_DIR / 'python-docstr-coverage.yaml'
DOCSTR_COVERAGE_STRICT_CONFIG = LINT_DIR / 'python-docstr-coverage-strict.yaml'

VALE_CONFIG = LINT_DIR / 'prose-vale.ini'
CODESPELL_CONFIG = LINT_DIR / 'prose-codespell.ini'

MARKDOWNLINT_CONFIG = LINT_DIR / 'markdown.markdownlint-cli2.yaml'
MDFORMAT_CONFIG = LINT_DIR / 'mdformat.toml'
MERMAID_CONFIG = LINT_DIR / 'mermaid.json'
