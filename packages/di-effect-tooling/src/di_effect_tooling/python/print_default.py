"""Print the default Python version from SSOT.

Responsibility: Emit the default Python version from pyproject policy.
Usage: Run `python -m di_effect_tooling.python.print_default`.
Boundary: No environment mutation beyond stdout output.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.python.policy import get_python_default
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = ['main']

# ============================================================================
# Public API
# ============================================================================


def main() -> int:
    """Print the default Python version and return success.

    Returns:
        int: Exit code.
    """
    emit_line(get_python_default(repo_root()))
    return 0


# ============================================================================
# Module State
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
