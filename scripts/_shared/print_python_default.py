"""Print the default Python version from pyproject SSOT."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._logging import emit_line
from scripts._shared._python_config import get_python_default

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    emit_line(get_python_default(SCRIPT_ROOT))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
