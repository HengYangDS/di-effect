"""Python lint config path constants.

Responsibility: own canonical Python lint config paths under the shared lint root.
Usage: imported by Python lint CLIs and policy catalog helpers.
Boundary: Python lint config constants only.
"""

# ============================================================================
# Imports
# ============================================================================

from .roots import PYTHON_LINT_DIR

# ============================================================================
# Types and Constants
# ============================================================================

BANDIT_CONFIG = PYTHON_LINT_DIR / 'bandit.toml'
IMPORT_LINTER_CONFIG = PYTHON_LINT_DIR / 'import-linter.ini'
DOCSTR_COVERAGE_CONFIG = PYTHON_LINT_DIR / 'docstr-coverage.yaml'
DOCSTR_COVERAGE_STRICT_CONFIG = PYTHON_LINT_DIR / 'docstr-coverage-strict.yaml'
