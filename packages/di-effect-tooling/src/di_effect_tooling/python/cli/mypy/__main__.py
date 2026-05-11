"""Package entrypoint for the mypy CLI surface.

Responsibility: expose the packaged mypy entrypoint for the canonical quality command surface.
Usage: public callers should prefer `di-effect repo check quality mypy`.
Boundary: entrypoint shell only; CLI/runtime behavior lives in the sibling package surface.
"""

# ============================================================================
# Imports
# ============================================================================

from .control import main

# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
