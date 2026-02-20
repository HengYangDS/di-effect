"""Print the default Python version from pyproject SSOT."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._python_config import get_python_default

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


def main() -> int:
    print(get_python_default(SCRIPT_ROOT))
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
