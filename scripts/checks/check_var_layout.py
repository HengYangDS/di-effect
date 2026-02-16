"""Fail if var/ contains non-canonical top-level entries."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List

from scripts._shared._artifact_policy import VAR_CANONICAL_DIRS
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


def main() -> int:
    root = repo_root()
    var_root = root / 'var'
    if not var_root.exists():
        print('var/ directory not found.')
        return 0

    offenders: List[Path] = []
    for entry in sorted(var_root.iterdir()):
        name = entry.name
        if name in VAR_CANONICAL_DIRS:
            if entry.is_file():
                offenders.append(entry)
            continue
        offenders.append(entry)

    if offenders:
        print('Unexpected entries found under var/:')
        for entry in offenders:
            print(f'- {entry.relative_to(root)}')
        print('Use RUN-50 to normalize the var/ layout.')
        return 1

    print('var/ layout check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
