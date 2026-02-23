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
    'IMPORT_LINTER_CONFIG',
    'LINT_DIR',
    'LINT_MARKDOWN_DIR',
    'LINT_PROSE_DIR',
    'LINT_PYTHON_DIR',
    'MARKDOWNLINT_CONFIG',
    'MDFORMAT_CONFIG',
    'MERMAID_CONFIG',
    'VALE_CONFIG',
]

# ============================================================================
# Config
# ============================================================================

LINT_DIR = Path('.config/lint')
LINT_MARKDOWN_DIR = LINT_DIR / 'markdown'
LINT_PROSE_DIR = LINT_DIR / 'prose'
LINT_PYTHON_DIR = LINT_DIR / 'python'

BANDIT_CONFIG = LINT_PYTHON_DIR / 'bandit.toml'
IMPORT_LINTER_CONFIG = LINT_PYTHON_DIR / 'import-linter.ini'
DOCSTR_COVERAGE_CONFIG = LINT_PYTHON_DIR / 'docstr-coverage.yaml'

VALE_CONFIG = LINT_PROSE_DIR / 'vale.ini'
CODESPELL_CONFIG = LINT_PROSE_DIR / 'codespell.ini'

MARKDOWNLINT_CONFIG = LINT_MARKDOWN_DIR / '.markdownlint-cli2.yaml'
MDFORMAT_CONFIG = LINT_MARKDOWN_DIR / '.mdformat.toml'
MERMAID_CONFIG = LINT_MARKDOWN_DIR / 'mermaid.json'
