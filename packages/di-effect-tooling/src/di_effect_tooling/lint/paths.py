"""Lint configuration path constants.

Responsibility: Centralize lint config locations for repo scripts.
Usage: Import in lint and policy scripts to resolve config paths.
Boundary: Does not validate file existence or perform I/O.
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
    'MARKDOWN_LINT_DIR',
    'MARKDOWNLINT_CONFIG',
    'MDFORMAT_CONFIG',
    'MERMAID_CONFIG',
    'PROSE_LINT_DIR',
    'PYTHON_LINT_DIR',
    'VALE_CONFIG',
]

# ============================================================================
# Types and Constants
# ============================================================================

LINT_DIR = Path('.config/lint')
PYTHON_LINT_DIR = LINT_DIR / 'python'
MARKDOWN_LINT_DIR = LINT_DIR / 'markdown'
PROSE_LINT_DIR = LINT_DIR / 'prose'

BANDIT_CONFIG = PYTHON_LINT_DIR / 'bandit.toml'
IMPORT_LINTER_CONFIG = PYTHON_LINT_DIR / 'import-linter.ini'
DOCSTR_COVERAGE_CONFIG = PYTHON_LINT_DIR / 'docstr-coverage.yaml'
DOCSTR_COVERAGE_STRICT_CONFIG = PYTHON_LINT_DIR / 'docstr-coverage-strict.yaml'

VALE_CONFIG = PROSE_LINT_DIR / 'vale.ini'
CODESPELL_CONFIG = PROSE_LINT_DIR / 'codespell.ini'

MARKDOWNLINT_CONFIG = MARKDOWN_LINT_DIR / '.markdownlint-cli2.yaml'
MDFORMAT_CONFIG = MARKDOWN_LINT_DIR / 'mdformat.toml'
MERMAID_CONFIG = MARKDOWN_LINT_DIR / 'mermaid.json'
