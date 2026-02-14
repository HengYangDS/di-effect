"""Print the default Python version from pyproject SSOT."""

import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._python_config import get_python_default  # noqa: E402


def main() -> int:
    print(get_python_default(SCRIPT_ROOT))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
