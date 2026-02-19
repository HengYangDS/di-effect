"""Fail if tests are not organized under component subdirectories."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Set

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import repo_root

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


def _check_layer(layer_root: Path, allowed_files: Set[str]) -> List[Path]:
    """Internal helper for check layer."""
    offenders: List[Path] = []
    if not layer_root.exists():
        return offenders
    for entry in sorted(layer_root.iterdir()):
        if entry.is_file():
            if entry.name in allowed_files:
                continue
            if entry.suffix == '.py':
                offenders.append(entry)
    return offenders


def main() -> int:
    root = repo_root()
    tests_root = root / 'tests'
    if not tests_root.exists():
        print('tests/ directory not found.')
        return 0

    layers: Dict[str, Set[str]] = {
        'unit': {'__init__.py'},
        'integration': {'__init__.py'},
        'property': {'__init__.py'},
        'e2e': {'__init__.py'},
    }

    offenders: List[Path] = []
    for layer, allowed in layers.items():
        offenders.extend(_check_layer(tests_root / layer, allowed))

    if offenders:
        print('Unexpected test files found at layer root:')
        for entry in offenders:
            print(f'- {entry.relative_to(root)}')
        print('Move tests under tests/<layer>/<component>/ or tests/e2e/<domain>/.')
        return 1

    print('Test layout check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
