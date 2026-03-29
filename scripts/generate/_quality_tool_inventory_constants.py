"""Constants for quality inventory generator classification rules.

Responsibility: Hold stable regex and token tables used by generator-only classification helpers.
Usage: Import from generate_quality_tool_inventory without duplicating long token tables inline.
Boundary: Pure constant definitions only; no filesystem, runtime, or CLI behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import re

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'QUALITY_COMMAND_TOKENS',
    'QUALITY_RECIPE_LINE_RE',
    'QUALITY_RECIPE_TOKENS',
]

# ============================================================================
# Types and Constants
# ============================================================================

QUALITY_RECIPE_LINE_RE = re.compile(r'^([A-Za-z0-9][A-Za-z0-9_-]*)(?:\s+[^:]+)?:(?:\s+.*)?$')
QUALITY_RECIPE_TOKENS = (
    'check',
    'lint',
    'format',
    'policy',
    'quality',
    'governance',
    'precommit',
    'doc',
    'type',
    'compliance',
    'security',
)
QUALITY_COMMAND_TOKENS = (
    'scripts/checks/',
    'scripts.checks.',
    'scripts/run/run_',
    'scripts.run.run_',
    'ruff',
    'mypy',
    'ty',
    'pre_commit',
    'bandit',
    'pip_audit',
    'import_linter',
    'markdownlint',
    'mdformat',
    'docformatter',
    'pydoclint',
    'docstr_coverage',
    'vale',
    'codespell',
    'yamllint',
    'actionlint',
    'hadolint',
    'shfmt',
    'taplo',
    'spectral',
    'gitleaks',
    'glab ci lint',
)
