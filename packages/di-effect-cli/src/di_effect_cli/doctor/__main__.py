"""di-effect console entrypoint.

Responsibility: Launch the di-effect CLI application.
Usage: Installed as the ``di-effect`` console script; also runs as a module.
Boundary: No library utilities beyond CLI startup.
"""

# ============================================================================
# Imports
# ============================================================================

import sys

from di_effect_cli.doctor.runtime.app import build_app
from di_effect_cli.errors import run_app

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the di-effect CLI on the process arguments and return its exit code."""
    return run_app(build_app(), sys.argv[1:])


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == "__main__":
    raise SystemExit(main())
