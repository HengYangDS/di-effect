"""Markdown lint policy logic.

Responsibility: Build markdownlint commands and provide fingerprinting/caching.
Usage: Imported by policy execution, check scripts, and preflight cache modules.
Boundary: CLI command construction and caching; no direct process spawning.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Sequence

from di_effect_tooling.process.commands import build_module_command

# ============================================================================
# Public API
# ============================================================================


def build_markdownlint_command(
    rel_all: Sequence[str],
    *,
    use_scripts: bool = True,
) -> List[str]:
    """Build the markdownlint command for targeted or full-tree scans.

    Args:
        rel_all (Sequence[str]): Relative paths to lint.
        use_scripts (bool): Whether to use legacy scripts as entrypoints.

    Returns:
        List[str]: Executable command parts.
    """
    if rel_all:
        module = (
            'scripts.run.doc_checks_markdown_lint'
            if use_scripts
            else 'di_effect_tooling.lint.markdown'
        )
        return build_module_command(
            module,
            '--cache',
            *rel_all,
        )
    return build_module_command('scripts.checks.check_markdown_lint')
