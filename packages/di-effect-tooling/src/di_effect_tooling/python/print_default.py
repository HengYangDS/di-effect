"""Print the default Python version from SSOT.

Responsibility: Emit the default Python version from pyproject policy.
Usage: Imported by bootstrap helpers that need the policy default Python version.
Boundary: No environment mutation beyond stdout output.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.python.policy import get_python_default
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Print the default Python version and return success."""
    emit_line(get_python_default(repo_root()))
    return 0
